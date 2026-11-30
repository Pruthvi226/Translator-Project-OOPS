# Local Docker guide

Install Docker Engine with Compose v2. Copy `.env.example` to `.env` if one does not exist. Set a strong `JWT_SECRET` and a URL-safe `POSTGRES_PASSWORD` in that private file. Set `GEMINI_API_KEY` when an authorized account is available. Leave experimental flags off for the normal CPU profile.

```bash
docker compose config --quiet
docker compose build
docker compose up -d
docker compose ps
docker compose logs --tail=100 api
curl -fsS http://127.0.0.1:8080/health
curl -fsS http://127.0.0.1:8080/ready
docker compose down
```

The browser uses the same origin at `http://127.0.0.1:8080`. The `db` service has an internal network and named volume. Ordinary shutdown preserves it. Reserve volume deletion for isolated test projects. If your password requires URL escaping, provide `COMPOSE_DATABASE_URL` separately with the encoded connection string. Change `APP_PORT` when 8080 is in use.

The image stages isolate the Node build and Python dependency installation. The default standalone runtime uses one non-root process. The optional dependencies and external weights are operator-controlled. Kaggle lacked a Docker CLI and daemon, so GitHub Actions handles container verification.

The CPU runtime uses the Alpine 3.23 security repository. Use `APP_BUILD_TARGET=advanced` for the separate glibc/Torch profile on an authorized inference host. It has a different dependency and scan scope.
