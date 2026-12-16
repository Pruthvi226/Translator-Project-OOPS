# Runtime settings

| Settings | Purpose |
|---|---|
| `ENVIRONMENT`, `DATABASE_URL`, `JWT_SECRET` | Production requires PostgreSQL and an explicitly set strong signing secret. Render injects database and port settings. |
| `PORT`, `APP_PORT`, `POSTGRES_PASSWORD` | Runtime internal port, local host port and local database password. The default internal port is 8000. |
| `GEMINI_API_KEY`, `GEMINI_MODEL`, `PROVIDER_ORDER` | Official remote translation. Server-only key, configured model and comma-separated provider ordering. |
| `PROVIDER_TIMEOUT`, `PROVIDER_RETRIES`, `RATE_LIMIT`, `MAX_UPLOAD_MB` | Per-attempt protection, retry budget, app rate limit and upload size. |
| `APP_BUILD_TARGET`, `ENABLE_MARIAN`, `ENABLE_SPEECH`, `HF_HOME` | Set the separate glibc target to `advanced` when the optional Torch stack is needed. Mount a prepared model cache for Marian. |
| `QUALITY_ENABLED`, `QUALITY_MODEL`, `QUALITY_ARTIFACT_PATH`, `QUALITY_ARTIFACT_SHA256` | Operator-pinned inference. Both supported models remain disabled by default. |
| `ENABLE_EXPERIMENTAL_ROUTING`, `ROUTING_ALLOWED_USER_IDS`, `ROUTING_PROVIDERS`, `ROUTING_TIMEOUT`, `ROUTING_LOGIT_THRESHOLD` | Explicit experimental controls. Allowlist existing account IDs rather than self-asserted email addresses. |
| `CORS_ORIGINS`, `RETENTION_DAYS` | Keep same-origin in production. Configure allowed origins only when needed and review retention requirements. |

Keep secrets in the hosting secret store or ignored local environment files.
