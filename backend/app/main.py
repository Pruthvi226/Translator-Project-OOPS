import asyncio
import os
from collections import OrderedDict, deque
from contextlib import asynccontextmanager
from datetime import timedelta
import json
import logging
import jwt
from time import monotonic, perf_counter
from uuid import uuid4
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from pathlib import PurePosixPath
from pydantic import ValidationError
from sqlalchemy import delete, select, text
from .ai.providers import ProviderUnavailable, build_providers
from .config import get_settings
from .database import Record, RevokedSession, SessionLocal, engine, now
from .migrations import migrate
from .services import distributed
from .services.operational_metrics import OperationalMetrics
from .routes.api import router, run_document
from .routes.routing import router as routing_router
from .routes.quality import Predictor, router as quality_router
from .services.rag import KnowledgeBase
from .services.translation import TranslationService


class WorkspaceFiles(StaticFiles):
    async def get_response(self, path, scope):
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            headers = dict(scope.get('headers', []))
            reserved = path.split('/', 1)[0] in {'api', 'health', 'ready', 'docs', 'redoc', 'assets'}
            if (exc.status_code != 404 or reserved or PurePosixPath(path).suffix
                    or b'text/html' not in headers.get(b'accept', b'')):
                raise
            return await super().get_response('index.html', scope)


class JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({'level': record.levelname, 'event': record.getMessage(),
                           **{key: getattr(record, key) for key in ('request_id', 'status', 'latency_ms', 'provider', 'error_type') if hasattr(record, key)}})


handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
logger = logging.getLogger('fluentflow')
logger.handlers = [handler]
logger.setLevel(logging.INFO)
logger.propagate = False


def create_app(settings=None, providers=None, db_engine=None, session_factory=None):
    settings = settings or get_settings()
    selected_engine = db_engine or engine
    factory = session_factory or SessionLocal

    @asynccontextmanager
    async def lifespan(app):
        migrate(selected_engine)
        if distributed.ENABLED:
            await asyncio.to_thread(distributed.setup)
        with factory() as db:
            db.execute(delete(Record).where(Record.created_at < now() - timedelta(days=settings.retention_days)))
            db.execute(delete(RevokedSession).where(RevokedSession.expires_at < now()))
            db.commit()
            interrupted = [] if distributed.ENABLED else list(db.scalars(select(Record.id).where(
                Record.kind == 'job', Record.data['status'].as_string().in_(['queued', 'running'])
            )))
        app.state.document_jobs = len(interrupted)

        async def recover():
            for job_id in interrupted:
                await run_document(app, job_id)

        recovery = asyncio.create_task(recover())

        async def retention():
            while True:
                await asyncio.sleep(3600)
                with factory() as db:
                    db.execute(delete(Record).where(Record.created_at < now() - timedelta(days=settings.retention_days)))
                    db.execute(delete(RevokedSession).where(RevokedSession.expires_at < now()))
                    db.commit()
        task = asyncio.create_task(retention())
        yield
        recovery.cancel()
        await asyncio.gather(recovery, return_exceptions=True)
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        if app.state.quality_tasks:
            await asyncio.gather(*app.state.quality_tasks, return_exceptions=True)
        for provider in app.state.translator.providers.values():
            if hasattr(provider, 'client'):
                await provider.client.aio.aclose()
                provider.client.close()

    app = FastAPI(title='FluentFlow AI', version='1.0.0', lifespan=lifespan)
    app.state.settings = settings
    app.state.session_factory = factory
    app.state.translator = TranslationService(settings, providers if providers is not None else build_providers(settings))
    app.state.knowledge = KnowledgeBase()
    app.state.quality = Predictor(settings) if settings.quality_enabled else None
    app.state.quality_tasks = set()
    app.state.route_cooldown = {}
    app.state.document_jobs = 0
    app.state.document_tasks = {}
    app.state.media_gate = asyncio.Semaphore(2)
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins.split(','),
                       allow_methods=['GET', 'POST', 'PATCH', 'DELETE'], allow_headers=['Authorization', 'Content-Type'])
    buckets = OrderedDict()

    @app.middleware('http')
    async def protect(request: Request, call_next):
        request_id = uuid4().hex
        started = perf_counter()
        if request.url.path.startswith('/api/'):
            # Do not trust forwarded headers. Apply distributed limits at the ingress for replicas.
            key = request.client.host if request.client else 'unknown'
            authorization = request.headers.get('authorization', '')
            if authorization.startswith('Bearer '):
                try:
                    claims = jwt.decode(authorization[7:], settings.jwt_secret, algorithms=['HS256'],
                                        issuer='fluentflow', audience='fluentflow-api',
                                        options={'require': ['sub', 'iat', 'exp']})
                    key = 'user:' + claims['sub']
                except (jwt.InvalidTokenError, TypeError, KeyError):
                    pass
            if distributed.ENABLED:
                try:
                    allowed = await asyncio.to_thread(distributed.allow, 'api', key, settings.rate_limit)
                except Exception:
                    return JSONResponse({'detail': 'Shared quota unavailable'}, 503)
                if not allowed:
                    return JSONResponse({'detail': 'Request limit reached', 'request_id': request_id},
                                        429, headers={'Retry-After': '60'})
            else:
                stamp = monotonic()
                bucket = buckets.setdefault(key, deque())
                buckets.move_to_end(key)
                while bucket and stamp - bucket[0] > 60:
                    bucket.popleft()
                if len(bucket) >= settings.rate_limit:
                    return JSONResponse({'detail': 'Request limit reached', 'request_id': request_id}, 429,
                                        headers={'Retry-After': '60'})
                bucket.append(stamp)
                while len(buckets) > 10000:
                    buckets.popitem(last=False)
        limit = (settings.max_upload_mb + 1) * 1024**2 if 'multipart/form-data' in request.headers.get('content-type', '') else 300000
        try:
            if int(request.headers.get('content-length', '0')) > limit:
                return JSONResponse({'detail': 'Request too large'}, 413)
        except ValueError:
            return JSONResponse({'detail': 'Invalid content length'}, 400)
        # Enforce a streaming limit as well, including chunked requests.
        received = 0
        original_receive = request._receive
        async def receive():
            nonlocal received
            message = await original_receive()
            received += len(message.get('body', b''))
            if received > limit:
                raise HTTPException(413, 'Request too large')
            return message
        request._receive = receive
        try:
            response = await call_next(request)
        except Exception as exc:
            logger.error('request_failed', extra={'request_id': request_id, 'error_type': type(exc).__name__})
            response = JSONResponse({'detail': 'Request could not be completed', 'request_id': request_id}, 500)
        response.headers.update({'X-Request-ID': request_id, 'X-Content-Type-Options': 'nosniff',
                                 'Referrer-Policy': 'same-origin', 'Cache-Control': 'no-store',
                                 'X-Frame-Options': 'DENY'})
        if settings.frontend_dist and request.url.path not in {'/docs', '/redoc'}:
            response.headers['Content-Security-Policy'] = (
                "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
                "font-src 'self' https://fonts.gstatic.com; img-src 'self' blob: data:; media-src 'self' blob:; "
                "connect-src 'self'; worker-src 'self' blob:; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")
        logger.info('request_completed', extra={'request_id': request_id, 'status': response.status_code,
                                                'latency_ms': round((perf_counter() - started) * 1000, 2)})
        return response

    @app.exception_handler(RequestValidationError)
    @app.exception_handler(ValidationError)
    async def validation_error(request, exc):
        # Pydantic's default errors echo input values, which can include passwords.
        return JSONResponse({'detail': [{'loc': list(e['loc']), 'msg': e['msg'], 'type': e['type']} for e in exc.errors()]}, 422)

    @app.exception_handler(ProviderUnavailable)
    async def provider_error(request, exc):
        return JSONResponse({'detail': str(exc)}, 503, headers={'Retry-After': '5'})

    @app.get('/health')
    @app.get('/health/live')
    def live():
        return {'status': 'ok', 'release': 'portfolio-queue-v1', 'distributed': distributed.ENABLED}

    @app.get('/ready')
    @app.get('/health/ready')
    def ready():
        try:
            with selected_engine.connect() as connection:
                connection.execute(text('SELECT 1'))
        except Exception:
            return JSONResponse({'status': 'not_ready', 'database': False}, 503)
        configured = bool(app.state.translator.providers)
        return JSONResponse({'status': 'ready' if configured else 'not_ready', 'database': True,
                             'provider_configured': configured, 'provider_connectivity_verified': False}, 200 if configured else 503)

    if distributed.ENABLED or os.getenv('OTEL_EXPORTER_OTLP_ENDPOINT'):
        app.add_middleware(distributed.TraceHTTP)
    app.add_middleware(OperationalMetrics, gauges=lambda: {
        'translation_queue_depth': app.state.translator.waiting,
        'translation_rejected_total': app.state.translator.rejected,
        'translation_tasks': len(app.state.translator.pending),
        'provider_circuit_skips_total': app.state.translator.skipped,
        'document_jobs': app.state.document_jobs,
    })
    app.include_router(router)
    app.include_router(quality_router)
    app.include_router(routing_router)
    if settings.frontend_dist:
        app.mount('/', WorkspaceFiles(directory=settings.frontend_dist, html=True), name='workspace')
    return app


app = create_app()
