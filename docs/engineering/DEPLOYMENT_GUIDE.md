# Deployment guide

Use the root Compose profile for React, FastAPI and PostgreSQL. See the [deployment README](../../deployment/README.md) for environment variables and service startup. The research profile runs the independent CLI in Kaggle with `requirements-research.txt` and accelerator-compatible PyTorch. An advanced inference profile needs separate authorized hosting and promotion evidence.

The Pages build and deployment jobs and the registry image publication job each require `refs/heads/master`. Research branch CI issues builds and verification only. Keep quality scoring disabled on deployments until admission criteria pass. A staging operator can configure the approved artifact path and SHA-256. Disable the feature flag or pin the prior checksum to roll back. Hosted verification and operational rollback remain open.

The SARR sandbox runs in the CPU profile from measured aggregate files. The GPU research profile runs the standalone SARR and routing CLIs. Preserve authenticated structural QE behavior and keep experimental model serving disabled. If maintaining the legacy optional external adapter, the container build requires `INSTALL_DEEP_TRANSLATOR=true` and runtime requires `ENABLE_DEEP_TRANSLATOR=true`. The default remains off because the optional package has an unresolved advisory.
