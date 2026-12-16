# Production readiness audit

| Surface | Verified evidence | Release consequence |
|---|---|---|
| English–Hindi text | Genuine pinned Marian CPU inference through signup, translation, private history and QE in native FastAPI. Two short requests, one multiline. | Usable local profile. It required about 1.16 GiB peak process RSS in this measurement. |
| Remote translation | Official configurable Gemini adapter exists. No authorized key was available in this session. | Auto-detection, Telugu and other configured directions lack a new genuine provider smoke. |
| OCR and documents | Native Pillow/Tesseract, format validation, bounded document extraction, download routes and regression tests. | OCR availability depends on installed packs. Documents preserve extracted order and paragraph breaks. |
| Speech and TTS | Browser dictation and playback depend on the browser and installed voices. Server ASR requires the optional runtime profile. | Genuine microphone, licensed voice and server ASR checks remain environment-dependent. |
| QE | Real checksum-pinned character TF–IDF CPU artifact served raw logits. Historical calibration is not promoted. | English–Hindi only. Operator supplies the artifact and hash. |
| Live experimental routing | Authenticated user-ID allowlist, bounded Gemini/Marian comparison, alternative timeout and failure tests with fixtures. | Live two-provider test requires an authorized Gemini key. Remains disabled by default. |
| Authentication | Existing bearer auth and Argon2 retained. Added persistent per-token logout and non-destructive schema adoption. | Browser credentials stay in memory. Refresh requires signing in. |
| Infrastructure | Same-origin container, PostgreSQL migrations, readiness, CI verification, Render Blueprint JSON Schema validation. | Workspace-level validation and deployment need Render access. |
| Research | Offline SARR and all measured artifacts remain available. | Offline experiments remain distinct from live behavior. |

The default profile has no transformer runtime, OCR GPU stack, optional scraping adapter or private checkpoints. [Operations](OPERATIONS_RUNBOOK.md) · [Release gates](../FINAL_ACCEPTANCE_MATRIX.md)

The follow-up native run passed genuine English OCR → Hindi translation and TXT → Hindi translation → DOCX download. The uploaded image used a synthetic English raster. The document test verified line order in the downloaded DOCX. [Native multimodal evidence](evidence/marian-multimodal.json)
