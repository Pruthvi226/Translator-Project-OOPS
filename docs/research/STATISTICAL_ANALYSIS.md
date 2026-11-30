# Statistical analysis

The primary estimand was paired test AP difference (two tuned XLM-R layers minus selected classical baseline). The source-group paired percentile bootstrap used 10,000 valid resamples, with seed 17. ΔAP was −0.1311, with a 95% interval of [−0.1642, −0.0958]. The result falls below the prespecified +0.03 practical improvement under this protocol.

The interval conditions on fitted models and this benchmark's sampling structure. It omits retraining variance, benchmark selection and unknown provider dependence. The primary endpoint was fixed before held-out scoring. Secondary comparisons and slices are descriptive and carry no multiplicity-adjusted significance claims.

Low-DA prevalence was 11.9% on train, 13.1% on validation, 11.3% on calibration and 55.2% on test. Differences in composition and labeling may accompany the clear prevalence shift. Brier and ECE show substantial probability miscalibration. A calibration fit on the development distribution cannot establish reliable risk estimates for the benchmark or for deployed providers.

## SARR exploratory effects

The source-group paired Brier difference between calibrated fusion and raw classical was −0.00357 with interval [−0.01115, 0.00367]. This interval describes fixed fitted systems in the 250-group development evaluation, and the effect includes both the gate and calibration. Resampling from the same development pool for controlled prevalence scenarios does not produce independent real target populations. Report the three training seeds separately from this paired sample uncertainty. [Fusion](FUSION_EXPERIMENTS.md) · [Shift](DISTRIBUTION_SHIFT_ANALYSIS.md)
