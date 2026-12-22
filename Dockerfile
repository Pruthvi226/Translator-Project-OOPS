FROM node:22-alpine AS frontend-build
WORKDIR /frontend
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.11-alpine3.23 AS python-deps
WORKDIR /build
COPY requirements-api.lock ./
RUN python -m venv /opt/fluentflow && /opt/fluentflow/bin/pip install --no-cache-dir -r requirements-api.lock
ARG ENABLE_OTLP=false
COPY backend/requirements-tracing.txt /tmp/trace.txt
RUN if [ "$ENABLE_OTLP" = "true" ]; then /opt/fluentflow/bin/pip install --no-cache-dir -r /tmp/trace.txt; fi


FROM python:3.11-alpine3.23 AS api
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN apk upgrade --no-cache && apk add --no-cache tesseract-ocr font-dejavu \
    tesseract-ocr-data-eng tesseract-ocr-data-osd tesseract-ocr-data-hin \
    tesseract-ocr-data-kan tesseract-ocr-data-tam tesseract-ocr-data-tel \
    tesseract-ocr-data-fra tesseract-ocr-data-spa tesseract-ocr-data-deu
COPY --from=python-deps /opt/fluentflow /opt/fluentflow
ENV PATH=/opt/fluentflow/bin:$PATH
ARG INSTALL_DEEP_TRANSLATOR=false
COPY requirements-optional-translation.txt ./
RUN if [ "$INSTALL_DEEP_TRANSLATOR" = "true" ]; then pip install --no-cache-dir -r requirements-optional-translation.txt; fi
COPY backend ./backend
RUN adduser -D appuser && chown -R appuser:appuser /app
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.getenv('PORT','8000')+'/health/live', timeout=3)"
CMD ["python", "-m", "backend.serve"]

# Explicit glibc/Torch profile intended for a separately authorized inference host.
FROM python:3.11-slim AS advanced
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr tesseract-ocr-hin tesseract-ocr-kan tesseract-ocr-tam \
    tesseract-ocr-tel tesseract-ocr-fra tesseract-ocr-spa tesseract-ocr-deu \
    fonts-dejavu-core libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements-api.lock requirements-ml.txt ./
RUN pip install --no-cache-dir -r requirements-api.lock -r requirements-ml.txt
COPY backend ./backend
COPY --from=frontend-build /frontend/dist /app/frontend-dist
ENV FRONTEND_DIST=/app/frontend-dist
RUN useradd --create-home appuser && chown -R appuser:appuser /app
USER appuser
EXPOSE 8000
CMD ["python", "-m", "backend.serve"]

# Default target: one full-stack service for VibeNest and similar Docker hosts.
FROM api AS standalone
COPY --from=frontend-build /frontend/dist /app/frontend-dist
ENV FRONTEND_DIST=/app/frontend-dist
