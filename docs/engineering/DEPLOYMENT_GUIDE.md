# Deployment guide

Use the root Compose profile for React, FastAPI and PostgreSQL. See the [deployment README](../../deployment/README.md) for environment variables and service startup. The research profile runs the independent CLI in Kaggle with `requirements-research.txt` and accelerator-compatible PyTorch. An advanced inference profile needs separate authorized hosting and promotion evidence.

The Pages build and deployment jobs and the registry image publication job each require `refs/heads/master`. Research branch CI issues builds and verification only. Keep quality scoring disabled on deployments until admission criteria pass. A staging operator can configure the approved artifact path and SHA-256. Disable the feature flag or pin the prior checksum to roll back. Hosted verification and operational rollback remain open.
