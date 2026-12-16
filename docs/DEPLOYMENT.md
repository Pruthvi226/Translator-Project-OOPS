# Deployment

## Frontend

- GitHub Pages serves `https://pruthvi226.github.io/Translator-Project-OOPS/`.
- `.github/workflows/pages.yml` deploys pushes to `main` and manual runs.
- Set the repository variable `VITE_API_BASE_URL` to the verified Render HTTPS origin.
- Do not set `VITE_STATIC_ONLY=true` for the live backend deployment.
- The workflow runs frontend linting, Vitest unit tests, Playwright browser tests,
  and an optimized Vite build.

## Backend

- `render.yaml` deploys the Docker backend from `main`.
- Use the actual provisioned HTTPS URL only after `GET /health/live` and
  `/health/ready` return success.
- Render must provide `DATABASE_URL`, `JWT_SECRET`, `GEMINI_API_KEY`,
  `GEMINI_MODEL`, `PROVIDER_ORDER`, `CORS_ORIGINS`, provider timeout/retry settings,
  rate limit, upload limit, and retention settings.
- The backend uses PostgreSQL in production and refuses SQLite and weak JWT secrets.
- `Base.metadata.create_all` creates the initial schema. Schema migrations must be
  reviewed before changing production table definitions.

## Rollback

1. Revert the merge commit or switch the merge PR base as approved.
2. Push the rollback commit to `main`; GitHub Pages and Render redeploy.
3. Restore the database snapshot if a migration was applied.
4. Re-run `/health/live`, `/health/ready`, authentication, and translation smoke tests.
