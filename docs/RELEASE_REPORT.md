# FluentFlow AI Release Report

## Repository

- Repository: `Pruthvi226/Translator-Project-OOPS`
- Production source branch: `upgrade/fluentflow-final-research-production`
- Known source commit: `cfb600befe056601cec0a65cb1d2320d1d63ff74`
- Backup branch: `backup/master-before-main-20261216`
- Merge PR: https://github.com/Pruthvi226/Translator-Project-OOPS/pull/2
- Target branch: `main`
- Final merge commit: `3c91872e29b06d829ab8839a33a577a9141104bc`
- Final default branch: `main`

## Verified Locally

- Backend: Ruff passed.
- Backend: 54 pytest tests passed.
- Frontend: ESLint passed.
- Frontend: 19 Vitest tests passed.
- Frontend: Vite production build passed.
- Docker: release image build passed.
- Dependency audit: frontend npm audit returned zero vulnerabilities after lockfile repair.
- GitHub Pages: build and deploy run `49854805019` passed.
- GitHub Pages: `https://pruthvi226.github.io/Translator-Project-OOPS/` responded 200.
- Render: service `fluentflow-research-demo-93zo` deployed successfully with service ID `srv-dchcl161egvs73drm4ig`.
- Render: backend URL `https://fluentflow-research-demo-93zo.onrender.com`
- Render: `/health/live` returned HTTP 200.
- Render: `/health/ready` returned HTTP 503; database connectivity was true and no Gemini provider was configured.
- Render: PostgreSQL `fluentflow-db-93zo` has status `available`, free plan, Oregon region, and expires `2027-01-15`.

## Release checks

The observations above describe a previous deployment. Confirm the database lifetime and export a private backup before expiry. Set GEMINI_API_KEY in the backend secret store and confirm the configured model is available to the account. Never expose the key in Vite. The blueprint now gates on /health/ready. This verifies configuration and SQL only. Before promoting, run a synthetic English to Hindi translation, repeat it and check cache_hit, then upload a TXT and download the completed result. Roll back the image if these fail.

Direct Gemini requests reuse an exact match from the same user's ten most recent translations within ten minutes, keyed by all request fields and model. Cache hits do not extend the original TTL. Inspect /api/v1/metrics with a test account. After three consecutive provider failures or a quota error, the process skips the provider for 30 seconds and admits a single probe. Fallback obeys configured order and request consent. Research routing remains experimental.

The API image uses the Tesseract executable directly. PNG, JPEG and static WebP header checks precede decoding. Linux child processes have CPU and memory limits and receive the image via standard input. Install Tesseract and the selected language packs locally. CI checks a synthetic PNG in the production image. The optional development stack may still use Pillow for plotting or fixture creation.

## Monitoring and staged load

Protect /internal/metrics at the ingress and configure METRICS_TOKEN using a dedicated random secret of at least 32 characters. Prometheus must send it via bearer credentials_file. Unconfigured and unauthorized scrapes return 404. Track the latency histogram, 5xx rate, active document jobs and circuit skips. No account or document identifiers are labels.

For k6 run scripts/staging_load.js with FLOW_STAGING_ORIGIN and comma-separated FLOW_STAGING_TOKENS in your environment. Use a separate disposable account per virtual user. Start at FLOW_VUS=1. Raise capacity only on isolated staging. The default reads history. FLOW_ALLOW_PROVIDER=yes permits five synthetic Gemini requests per user including repeat cache checks. Provider fees may apply. Configured thresholds are goals, not measured results.

DELETE /api/v1/documents/{id} cancels an owned queued or running translation. It prevents further chunks and removes the stored input. A request already sent to a provider may finish.
