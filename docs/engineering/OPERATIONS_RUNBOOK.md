# Operations runbook

Use `/health` for process liveness and `/ready` for database reachability and configured-provider readiness. Readiness makes no paid provider call. A missing configured provider causes 503, even if Research Lab is available. Investigate request IDs and provider error types in structured logs. Correlate key rotations, rate limits, memory and restart timing before retrying.

Use one worker and one replica while document jobs are in-process. Verify provider timeout, 429 behavior, and local workloads separately from authorized live translation and hosted load. Review PostgreSQL backups and recovery tests on the chosen plan. Schedule a bounded smoke using synthetic non-private content and rotate secrets through the secret store.

Authentication tokens expire and sign-out revokes the current token server-side. Keep login rate limiting at ingress when scaling horizontally. Operator access to experimental routing requires the account ID allowlist. Disable routing first when a provider or QE artifact becomes unreliable.
