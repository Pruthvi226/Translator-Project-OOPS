# Security report

The research branch uses read-only verification workflows. Image publication and Pages deployment require the master ref. The authenticated quality API is disabled by default, has bounded payloads and a checksum-pinned JSON artifact, and suppresses scores for busy, timeout or unavailable states. Its regression tests cover auth, unsupported language, artifact integrity and history isolation. Application tests cover account and record isolation. Browser tests verify that untrusted model output is rendered as text.

The initial frontend dependency scan reported three moderate and two critical findings, all in development dependencies. Updating Vitest and Vite and refreshing the lockfile cleared the npm audit snapshot. The production-only npm audit reported zero findings before the change. The Python lock audit initially reported 66 advisories across eight packages. Targeted upgrades of seven packages reduced that snapshot to one advisory, `PYSEC-2022-252`, on `deep-translator==1.11.4`, with no fixed release reported. That adapter is opt-in and disabled by default. The existing Gemini and browser-mode paths remain available.

The disposable PostgreSQL 17 CI stack passed a logical dump and restore into a separate database, including a sentinel row check. Hosted credentials, production backup and recovery, provider isolation in a deployed environment and incident response remain unverified. [Restore verification](https://github.com/Pruthvi226/Translator-Project-OOPS/actions/runs/46361255999/job/141656686813)

## SARR release isolation

The default API lock and Docker image exclude the `deep-translator` dependency. Its optional installation and runtime opt-in are separate. The application advertises this provider only when its two optional imports are available. The advisory remains applicable to the optional package, and no fixed release is reported. The default lock's fresh advisory scan returned zero known findings. [Package advisory](https://osv.dev/vulnerability/PYSEC-2022-252)

## Production release controls

The CPU runtime lock excludes the optional advisory-bearing adapter and now avoids NumPy and OpenCV. Logout revokes the current signed token using its SHA-256 fingerprint; the database never stores the bearer credential. Setup adds versioned schema objects without destructive migration. Experimental routing requires an existing operator-selected account ID and bounded calls. Default-image scanning and Python and npm dependency audits are part of the verification workflow. Hosted security and operations approval remain separate.

The first Debian-based production image passed startup and Compose, and failed the critical scan. Grype reported ten critical entries in curl, TIFF and XML runtime libraries. The updated CPU profile switches to Alpine 3.24 while retaining Tesseract and the language packs. The critical scan remains enforced. [Baseline scan failure](https://github.com/Pruthvi226/Translator-Project-OOPS/actions/runs/46379753400) · [Debian curl tracker](https://security-tracker.debian.org/tracker/CVE-2026-19931) · [Debian TIFF tracker](https://security-tracker.debian.org/tracker/CVE-2026-52490)

The Alpine 3.24 trial reduced critical findings to one, CVE-2026-58016 in GLib 2.88.4. The CPU build now targets the supported Alpine 3.23 line, whose GLib 2.86.5 package exceeds the Alpine security database's fixed 2.86.4-r0 version. The critical image gate remains enabled. [Alpine advisory](https://osv.dev/vulnerability/ALPINE-CVE-2026-58016) · [3.24 trial](https://github.com/Pruthvi226/Translator-Project-OOPS/actions/runs/46380767041)
