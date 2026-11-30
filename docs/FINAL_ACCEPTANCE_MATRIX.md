# Final acceptance matrix

| Gate | Evidence | Remaining scope |
|---|---|---|
| M0 repository and app | Protected SHA and GitHub default verified. Local Python, frontend and both Chromium suites exercised. GitHub built both containers and ran OCR and Compose smoke tests. | Hosted-provider verification requires an authorized deployment. |
| M1 real data and baselines | Pinned English–Hindi IndicQE-APE with 7,697 prepared human-labeled candidates. Source-group splits, calibration, structural and sparse logistic implemented and executed. | Independent WMT cross-year replication, additional classical families and language pairs. |
| M2 pretrained adaptation | XLM-R seed 17/29/43 and frozen head executed. Real epoch checkpoint hash verified and resumed from a workspace copy in a fresh process. | Cross-session persistent restore, regression/multitask comparison, COMETKiwi access and overlap audit, full fine-tuning. |
| M3 calibration and evaluation | Frozen comparisons, grouped interval, risk–coverage, reliability, ablations and exploratory slices. NLLB reference benchmark measured. Routing replay and non-oracle cost accounting covered by tests. | Matched light/strong candidates with independent human ratings and measured provider costs. Conformal coverage, held-out provider transfer and active learning unresolved. |
| M4 Research Lab | Measured aggregate JSON rendered in the workspace. Offline evidence and unavailable routing status exposed. Existing opt-in structural API compatible and benchmarked locally. | Promote only after external validation. Online fallback, XLM-R serving and live-provider checks remain open. |
| M5 reproducibility and portfolio | Manuscript, reproducibility commands, 18-paper matrix, 47 interview questions and evidence-backed resume bullets. GitHub CI builds both images, exercises Compose and verifies a disposable PostgreSQL dump and restore. | Archive and restore checkpoints across Kaggle sessions, production monitoring, production backup and recovery drill and hosted load testing. |

| Release | Status |
|---|---|
| Level A portfolio | Core offline English–Hindi portfolio evidence complete. The application demonstrates measured research and preserves tested user flows. |
| Level B scientific | Open. Requires prospective external validation, matched bilingual review and independent persistent restore. |
| Level C production | Open. Requires authorized deployment, representative load, operations, backups and rollback verification. |

Initial research SHA `191b90d7881d920bc78d1e7fff6daba33cacf4e8`. Protected master SHA `32586615eedb2b317a76206f2b23b5eee3ae071b`. [Research branch](https://github.com/Pruthvi226/Translator-Project-OOPS/tree/research/applied-science-upgrade) · [Manuscript](research/RESEARCH_MANUSCRIPT.md) · [Experiment evidence](research/MODEL_COMPARISON.md)

## SARR extension

| Phase | Verified evidence | Remaining scope |
|---|---|---|
| F0 and F1 | Fetched and verified both SHAs. Rebuilt historical classical evidence. Measured validation controls and froze an external eligibility protocol. | Compatible untouched parallel human QE judgments and explicit provider lineage. |
| F2 | Five-epoch budget across three seeds and four-layer depth pilot. | LoRA, multitask regression and overlap-cleared COMETKiwi. |
| F3 and F4 | Development-only JS, BBSE, EM, fusion, source-group paired intervals and upper-bound selection. Matched Marian/NLLB reference routing with fixed and random policies. | External shift, heavy-QE routing comparisons, independent bilingual evaluation and prospective confirmation. |
| F5 and F6 | CPU artifact-driven Research Lab, unchanged optional scoring API, blinded packet generator and default dependency isolation. | Live SARR feature promotion, cross-session recovery, deployment authorization and hosted load and operations. |

The scoped **Level A research prototype** is available. Level B and Level C remain open. [SARR results and release scope](FINAL_RELEASE_REPORT.md)

## Production preparation gates

| ID | Implementation and verification | Status | Release consequence |
|---|---|---|---|
| P0 | Branch and native runtime audit | PASS | Master remains unchanged. |
| P1a | `python -m tests.live_translation_smoke --provider marian` with a pinned optional cache | PASS | Real local English–Hindi, with history and multiline output. [Evidence](engineering/evidence/marian-smoke.json) |
| P1b | Same smoke with Gemini and broader configured languages | BLOCKED_EXTERNAL | Requires an authorized key and quota. |
| P2a | Pinned CPU TF–IDF and parity over 100 historical validation candidates | PASS | Experimental ranking only. [Parity](engineering/evidence/quality-parity.json) |
| P2b | Bounded, user-approved Gemini–Marian routing fixture tests | IMPLEMENTED_UNVERIFIED | Fixture behavior verified. A real two-provider smoke is credential-blocked. |
| P3 | Pytest unit/integration regression for auth, migration, tenant data, fallback, and inputs | PASS | Native functional evidence. |
| P4/P5 | Same-origin Docker and PostgreSQL checks in GitHub Actions | PASS | See the verified branch workflow for image/Compose and restoration evidence. |
| P6 | Render official Blueprint JSON Schema | PASS | No account-level validation. [Evidence](engineering/evidence/render-schema.json) |
| P7 | Render deploy, hosted load, monitoring and real provider check | BLOCKED_EXTERNAL | No production deployment. |
