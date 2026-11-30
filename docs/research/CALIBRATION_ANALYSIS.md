# Calibration analysis

SARR fits a Platt map for the gate on its dedicated probability-calibration groups. Batch correction uses score-only BBSE or EM, conditional on the development JS alarm and an available fit. BBSE refuses weakly separated class means or out-of-bounds estimates. EM refuses near-constant scores, nonconvergence and near-boundary estimates. Failed estimates are marked unavailable. The experiment scores the uncorrected prediction for fallback, without implying a production acceptance decision.

| Simulated prevalence | Uncorrected Brier | Alarm-gated BBSE | Alarm-gated EM | Oracle prevalence diagnostic |
|---|---:|---:|---:|---:|
| 0.12 | 0.099 | 0.110 | 0.118 | 0.099 |
| 0.25 | 0.176 | 0.197 | 0.216 | 0.163 |
| 0.50 | 0.334 | 0.257 | 0.273 | 0.218 |

Correction helped both estimators at 0.50 and made both worse in the other two scenarios. The oracle uses the constructed truth only to diagnose sensitivity. These batches cannot certify calibration under unknown provider, domain or concept shifts. Target likelihood depends on how well the source scores approximate posteriors. See the earlier [temperature, Platt and isotonic ablation](ABLATION_STUDY.md) for historical-label results and the [SARR artifact](results/sarr-experiment.json) for availability and metrics.
