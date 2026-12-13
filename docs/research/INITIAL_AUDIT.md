# Initial repository audit

The request named the files on the existing research branch. The default branch at `32586615eedb2b317a76206f2b23b5eee3ae071b` retains the Flask and GitHub Pages implementation. The new branch starts from `dd6eb23` on `research/applied-science-upgrade`, which retains the original history and adds the maintained application. The AWS ECS branch is a separate deployment line. [Repository](https://github.com/Pruthvi226/Translator-Project-OOPS) · [Starting research branch](https://github.com/Pruthvi226/Translator-Project-OOPS/tree/dd6eb23)

| Area | Starting state and acceptance gap |
| --- | --- |
| Application | Root `backend/app` and `frontend/src` are the maintained FastAPI and React entry points. Root `app.py` and static/template assets retain the Flask application. `AI-Translator-Pro` is a historical standalone implementation. |
| Providers and serving | `backend/app/ai/providers.py` and `marian.py` provide optional local or external generation. The CPU Marian provider is pinned and loads from a local cache. The routing endpoint and preview require guarded approvals and the configured provider pair. Production promotion requires independent bilingual validation and live provider verification. |
| Persistence and boundary controls | The canonical backend uses migrations, auth/session revocation, usage limits and identity-bound histories and documents. Existing tests cover isolation and disposable PostgreSQL recovery. Hosted deployment, backup drills and representative load remain open. |
| Translation evaluation | The opening section of `docs/VERIFICATION.md` and the original evaluation README predate the measured NLLB COMTAIL benchmark. The branch contains a real 64-source paired Marian/NLLB replay. Its warmer provider timings omit routing overhead. Raw matched predictions are outside Git. |
| Quality estimation | IndicQE-APE preparation and reference-free classical and XLM-R fits already exist. The original 1,019-source English–Hindi holdout favors char TF–IDF logistic (AP 0.746 vs. 0.615). The historical neural run has three seeds and a separate checkpoint restore. The holdout has a substantial label-prevalence shift. |
| Research lab | Existing UI consumes versioned aggregate study JSON. Historical and exploratory SARR evidence are available. Multilingual translation and independent human-rated candidate-pair evidence are missing. |
| Test and deployment inventory | GitHub Actions exercise API, frontend, Docker, Nginx, OCR and disposable PostgreSQL. Prior results are recorded in the release report. Optional heavyweight ML and paid provider functionality remain opt-in. |

The local checkpoint suite targets the detected RTX 3050 Laptop GPU (6 GiB VRAM), with CPU smoke and bounded batches. At kickoff there was about 32 GB free on the workspace drive and 16 reported logical processors. This run uses public checkpoints and data, with local storage for dataset text and translations.

[Prior verification](../VERIFICATION.md) · [Generation](results/generation.json) · [Paired routing](results/sarr-routing.json) · [Prior model comparison](MODEL_COMPARISON.md) · [Deployment gates](../FINAL_ACCEPTANCE_MATRIX.md)
