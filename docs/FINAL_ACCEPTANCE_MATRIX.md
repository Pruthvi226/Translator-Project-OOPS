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
