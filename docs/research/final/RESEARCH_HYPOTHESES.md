# Hypotheses

1. On English-to-Hindi WMT24, source-only benefit routing can approach standalone NLLB at a development-calibrated operating point. The primary criterion is a lower paired 95% interval endpoint above the prespecified -2 segment chrF++ margin.
2. The same operating point should reduce heavy invocations by at least 25%. This separate operational target cannot compensate for failing the quality criterion.
3. Sequential candidate features may improve matched-budget allocation while raising tail latency through extra inference. The benchmark separates these outcomes.
4. Calibration residual coverage, dispersion weighting and performance in German may fail under dataset or provider shifts. These are secondary evaluations.
