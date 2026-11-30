# Model comparison

Test prevalence was 0.552 on 1,019 independent prepared source groups. Rounded values are shown here. The exported reports include precision–recall coordinates, confusion matrices, reliability bins and risk–coverage coordinates.

| Metric | Char TF–IDF logistic | XLM-R seed 17, two tuned layers |
|---|---:|---:|
| Average precision | 0.746 | 0.615 |
| ROC-AUC | 0.661 | 0.558 |
| Macro F1 | 0.587 | 0.459 |
| Precision for low DA | 0.724 | 0.586 |
| Recall for low DA | 0.425 | 0.237 |
| Brier | 0.373 | 0.434 |
| Log loss | 1.104 | 1.262 |
| Equal-frequency ECE | 0.386 | 0.436 |
| Area under risk–coverage | 0.450 | 0.506 |
| Coverage | 0.676 | 0.777 |
| Low-DA fraction among accepted | 0.469 | 0.542 |

| Run | Validation AP | Session seconds | Peak CUDA allocated |
|---|---:|---:|---:|
| XLM-R tune seed 17 | 0.2025 | 71.3 | 1.40 GiB |
| XLM-R tune seed 29 | 0.1576 | 71.3 | 1.40 GiB |
| XLM-R tune seed 43 | 0.1760 | 64.4 | 1.40 GiB |
| XLM-R frozen seed 17 | 0.1331 | 48.5 | 1.12 GiB |

XLM-R has 277,453,825 parameters. Tuning updated 14,176,513 parameters. The frozen variant fitted 769. All four used one epoch, a microbatch of 8, accumulation of 4, FP16 autocast and a Tesla T4. Session time includes epoch work, local checkpoint writes and calibration. It excludes model and data loading.

| Evidence | Aggregate artifacts |
|---|---|
| Dataset lineage and classical selection | [Manifest](results/indicqe-manifest.json) · [Classical fit](results/classical-fit.json) |
| Neural fit and resource usage | [Seed 17](results/xlm17-fit.json) · [Seed 29](results/xlm29-fit.json) · [Seed 43](results/xlm43-fit.json) · [Frozen fit](results/frozen17-fit.json) · [Environment](results/environment.json) |
| Evaluation inputs and results | [Primary freeze](results/primary-freeze.json) · [Primary report](results/primary-report.json) · [Ablation freeze](results/frozen-freeze.json) · [Frozen report](results/frozen-report.json) |
| Descriptive diagnostics | [Slices](results/slices.json) · [Local API timing](results/local-api.json) |

| Additional evidence | [Checkpoint restoration](results/checkpoint-local-restore.json) · [NLLB reference benchmark](results/generation.json) |

## Research model card

The TF–IDF logistic model and XLM-R models score English-source and Hindi-candidate pairs with no reference at inference. The target is the publisher's low-DA criterion. Test prevalence differs sharply from calibration prevalence, and held-out selective risk is high for both systems at development-selected thresholds. The experiment artifacts support model comparison. The validated deployment scope requires a separate provider and domain evaluation.

## SARR development comparison

The 0.746 versus 0.615 comparison above remains historical. The new two-layer XLM-R trains for up to five epochs without returning to those outcomes. It reached 0.344 mean best validation AP across three seeds, compared with 0.358 for classical. SARR measured gate and calibration variants on a separate development role. [Neural tuning](NEURAL_OPTIMIZATION.md) · [Fusion variants](FUSION_EXPERIMENTS.md)
