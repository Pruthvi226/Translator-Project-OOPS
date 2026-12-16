"""Explicit opt-in two-provider experiment with no target-prior correction."""
import asyncio
from time import monotonic, perf_counter

from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel, ConfigDict, Field, field_validator

from ..ai.providers import ProviderUnavailable
from ..security import current_user
from ..schemas import TranslationRequest
from ..services.promotion import assessment
from .quality import QualityRequest, estimate

router = APIRouter(prefix="/api/v1/translation")


@router.get("/routing/promotion")
def promotion(user=Depends(current_user)):
    # No verified production evidence bundle is installed in this release.
    return assessment({})


class RouteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    text: str = Field(min_length=1, max_length=400)
    compare: bool = False

    @field_validator("text")
    @classmethod
    def single_segment(cls, value):
        if "\n" in value or "\r" in value:
            raise ValueError("Experimental routing accepts one paragraph")
        return value


@router.get("/routing/capabilities")
def capabilities(request: Request, user=Depends(current_user)):
    return {"enabled": request.app.state.settings.routing_allowed(user.id), "direction": "en-hi", "experimental": True}


@router.post("/route")
async def route(body: RouteRequest, request: Request, user=Depends(current_user)):
    settings = request.app.state.settings
    if not settings.routing_allowed(user.id):
        raise HTTPException(404, "Experimental routing unavailable")
    predictor = request.app.state.quality
    if predictor is None or predictor.kind != "char_tfidf":
        raise HTTPException(503, "Experimental routing requires the pinned TF–IDF model")
    configured = [name.strip() for name in settings.routing_providers.split(",")]
    if (len(configured) != 2 or set(configured) != {"gemini", "marian"}):
        raise HTTPException(503, "Configure two distinct authorized routing providers")
    service = request.app.state.translator
    initial, alternative = configured
    if initial not in service.providers:
        raise HTTPException(503, "Initial provider unavailable")
    started = perf_counter()
    rows = []

    async def candidate(name):
        if name not in service.providers or request.app.state.route_cooldown.get(name, 0) > monotonic():
            raise ProviderUnavailable("Provider unavailable or cooling down")
        payload = TranslationRequest(text=body.text, src_lang="en", target_lang="hi",
                                     provider=name, allow_fallback=False)
        begin = perf_counter()
        try:
            result = await service.experimental_call(service.providers[name], payload)
        except Exception as exc:
            request.app.state.route_cooldown[name] = monotonic() + 30
            raise ProviderUnavailable("Experimental provider call failed") from exc
        translation = result.output.translated_text
        quality = await estimate(QualityRequest(source=body.text, translation=translation[:2000],
                                 source_lang="en", target_lang="hi"), request) if len(translation) <= 2000 else {}
        row = {"provider": name, "translation": translation, "raw_score": quality.get("raw_score"),
               "latency_ms": round((perf_counter() - begin) * 1000, 2)}
        rows.append(row)
        return row

    reason = "quality_unavailable"
    try:
        async with asyncio.timeout(settings.routing_timeout):
            first = await candidate(initial)
            value = first["raw_score"]
            if value is not None and (body.compare or value > settings.routing_logit_threshold):
                await candidate(alternative)
                reason = "compared" if rows[-1]["raw_score"] is not None else "alternative_quality_unavailable"
            elif value is not None:
                reason = "initial_below_experimental_threshold"
    except TimeoutError:
        reason = "routing_deadline"
    except ProviderUnavailable:
        reason = "provider_unavailable"

    if not rows:
        raise HTTPException(503, "No candidate returned before the routing deadline")
    scored = [row for row in rows if row["raw_score"] is not None]
    chosen = min(scored, key=lambda row: row["raw_score"]) if scored else rows[0]
    return {"experimental": True, "model_version": predictor.version, "direction": "en-hi",
            "calibration_status": "unvalidated_for_live_traffic", "shift_correction": "unavailable_without_target_batch",
            "reason": reason, "candidates": rows, "selected": chosen,
            "warning": "Experimental rank comparison. Independently review important translations.",
            "latency_ms": round((perf_counter() - started) * 1000, 2)}
