# Baseline results

| Model | Validation AP at C = 0.1 | C = 1 | C = 10 |
|---|---:|---:|---:|
| Structural L2 logistic | 0.3085 | 0.3133 | 0.3152 |
| Character TF–IDF L2 logistic | 0.3286 | 0.3580 | 0.3311 |

Validation prevalence was 0.1309 across 1,001 examples. The selected head is TF–IDF logistic with C = 1. Feature transformations were fitted on the training split. The classical calibration transform and operating threshold were fitted on the separate calibration split. A checksum-pinned structural JSON export also exists. It requires separate approval and is currently disabled in the application.

Measured result files are indexed in [Model comparison](MODEL_COMPARISON.md). No data rows, trained weights or serving credentials are distributed with this report.
