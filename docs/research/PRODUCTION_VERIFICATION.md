# Production verification

The canonical entry points are the FastAPI API and React workspace. Existing feature scope includes translation, account history, OCR, speech, documents and tutoring. The earlier branch exercised Linux Docker, Nginx and disposable PostgreSQL. Current work keeps research inference and checkpoints out of the default application startup.

The clean frontend lock audit reported `ws` and `minimatch`. The scoped lock update changes them to 8.23.2 and 11.0.13 respectively. Initial Vitest and Vite commands were blocked by Windows child-process restrictions in the sandbox. Escalated execution passed the build and 18 component tests. The browser setup required the pinned Playwright Chromium revision. Browser fixtures abort the external font stylesheet to avoid timing out while testing local application flows. [ws advisory](https://github.com/advisories/GHSA-37g9-w4hg-h9qr) · [minimatch advisory](https://github.com/advisories/GHSA-3924-r96c-gp9w)

The new router's replay and live sequential runner are local research workflows. The production application displays the benchmark evidence while its provider behavior remains governed by the existing application configuration. Hosted behavior and representative load remain separate gates.

## Local verification

- Python 50 tests passed. Ruff passed. The Windows pytest run used a workspace-local temporary directory.
- The React suite with the Research Lab evidence passed 19 tests. Both Chromium suites completed with 10 tests across desktop and mobile. The production Vite build passed. A clean dependency install after the two lockfile fixes reported zero audit findings.
- A native FastAPI smoke exercised the pinned Marian model against isolated SQLite, including authenticated history, multiline preservation and deletion. The real candidate then reached the separately enabled, checksum-pinned char TF–IDF endpoint, which returned an experimental score. The two request times were 26,835.43 ms cold and 770.63 ms on the second, multiline request. These are functional smoke timings on different inputs. [Native Windows evidence](results/native-marian-windows.json)

[Prior production verification](../VERIFICATION.md) · [Release gates](../FINAL_ACCEPTANCE_MATRIX.md)
