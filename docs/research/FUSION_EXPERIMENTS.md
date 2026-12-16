# Fusion experiments

The base learners trained on earlier train groups, with base selection on validation. For SARR, raw base logits produced scores without reusing earlier calibration maps. The meta split fitted the fixed mixture, logistic stack and sigmoid gate. Separate groups fitted the gate Platt map, selected policy thresholds, and evaluated outcomes.

| Variant | AP | Brier |
|---|---:|---:|
| Raw classical | 0.320 | 0.1019 |
| Raw XLM-R | 0.266 | 0.1039 |
| Equal mixture | 0.324 | 0.0995 |
| Meta-selected fixed mixture | 0.302 | 0.1013 |
| Logistic stacking | 0.305 | 0.1008 |
| Dynamic gate | 0.327 | 0.0987 |
| Gate without disagreement | 0.327 | 0.0987 |
| Gate without score-distance feature | 0.310 | 0.1009 |
| Platt-calibrated gate | 0.327 | 0.0983 |

The calibrated gate minus raw classical paired Brier difference was −0.00357, with 95% source-group percentile interval [−0.01115, 0.00367] across 10,000 draws. This comparison includes a calibration change as well as fusion, and its interval includes zero. Removing disagreement barely changed performance. The evidence does not justify replacing the simpler classifier. [Artifact](results/sarr-experiment.json)
