# Security report

The research branch uses read-only verification workflows. Image publication and Pages deployment require the master ref. The authenticated quality API is disabled by default, has bounded payloads and a checksum-pinned JSON artifact, and suppresses scores for busy, timeout or unavailable states. Its regression tests cover auth, unsupported language, artifact integrity and history isolation. Application tests cover account and record isolation. Browser tests verify that untrusted model output is rendered as text.

The initial frontend dependency scan reported three moderate and two critical findings, all in development dependencies. Updating Vitest and Vite and refreshing the lockfile cleared the npm audit snapshot. The production-only npm audit reported zero findings before the change. The Python lock audit initially reported 66 advisories across eight packages. Targeted upgrades of seven packages reduced that snapshot to one advisory, `PYSEC-2022-252`, on `deep-translator==1.11.4`, with no fixed release reported. That adapter is opt-in and disabled by default. The existing Gemini and browser-mode paths remain available.

Hosted credentials, provider isolation in a deployed environment, PostgreSQL backup/restore and incident response remain unverified.
