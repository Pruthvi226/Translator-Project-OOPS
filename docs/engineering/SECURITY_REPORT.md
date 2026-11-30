# Security report

The research branch uses read-only verification workflows. Image publication and Pages deployment require the master ref. The authenticated quality API is disabled by default, has bounded payloads and a checksum-pinned JSON artifact, and suppresses scores for busy, timeout or unavailable states. Its regression tests cover auth, unsupported language, artifact integrity and history isolation. Application tests cover account and record isolation. Browser tests verify that untrusted model output is rendered as text.

The initial frontend dependency scan reported three moderate and two critical findings, all in development dependencies. Updating Vitest and Vite and refreshing the lockfile cleared the npm audit snapshot. The production-only npm audit reported zero findings before the change. Dependency scanning reports known advisories returned by its source.

Hosted credentials, provider isolation in a deployed environment, PostgreSQL backup/restore and incident response remain unverified.
