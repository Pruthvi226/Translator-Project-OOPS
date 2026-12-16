# Statistical analysis

## Windows classical reproduction

Restored char TF–IDF and structural logistic predictions share 1,019 historical IndicQE test candidates and 1,019 prepared source groups. The bootstrap sampled those groups with replacement (seed 17, 3,000 valid draws) and recomputed average precision for both models per draw. The point difference was +0.0175 and the percentile 95% interval was [+0.0042, +0.0310]. This describes uncertainty conditional on the two rebuilt fits and the historical cohort. Calibration and observed selective risk remain problematic even where ranking improves. [Machine-readable recheck](results/indicqe-windows-recheck.json)

## FLORES paired comparison

The primary contrast is the frozen cascade against expected uniform random allocation at the observed escalation count of 264 out of 1,012. The paired contribution of each input compares the selected candidate score to its expected random-policy score. Across 3,000 bootstrap draws, articles are resampled jointly for both policies. The point improvement is +3.239 and the 95% percentile interval is [2.304, 4.179] chrF++ points. This is conditional on the trained model, frozen thresholds and fixed realized escalation fraction. Secondary policies and domain subsets are descriptive comparisons with unadjusted intervals. No adjusted family-wide significance claim is made.

The primary estimand was paired test AP difference (two tuned XLM-R layers minus selected classical baseline). The source-group paired percentile bootstrap used 10,000 valid resamples, with seed 17. ΔAP was −0.1311, with a 95% interval of [−0.1642, −0.0958]. The result falls below the prespecified +0.03 practical improvement under this protocol.

The interval conditions on fitted models and this benchmark's sampling structure. It omits retraining variance, benchmark selection and unknown provider dependence. The primary endpoint was fixed before held-out scoring. Secondary comparisons and slices are descriptive and carry no multiplicity-adjusted significance claims.

Low-DA prevalence was 11.9% on train, 13.1% on validation, 11.3% on calibration and 55.2% on test. Differences in composition and labeling may accompany the clear prevalence shift. Brier and ECE show substantial probability miscalibration. A calibration fit on the development distribution cannot establish reliable risk estimates for the benchmark or for deployed providers.

## SARR exploratory effects

The source-group paired Brier difference between calibrated fusion and raw classical was −0.00357 with interval [−0.01115, 0.00367]. This interval describes fixed fitted systems in the 250-group development evaluation, and the effect includes both the gate and calibration. Resampling from the same development pool for controlled prevalence scenarios does not produce independent real target populations. Report the three training seeds separately from this paired sample uncertainty. [Fusion](FUSION_EXPERIMENTS.md) · [Shift](DISTRIBUTION_SHIFT_ANALYSIS.md)
