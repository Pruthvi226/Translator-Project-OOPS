# Distribution shift analysis

Historical calibration and test prevalence were 11.3% and 55.2%. This difference identifies a change in label frequency. It cannot identify stable class-conditional features, stable annotation practices or concept shift. No development row in the prepared dataset had a provider ID. Provider-only controls were therefore unavailable.

The SARR experiment allocated 1,001 calibration source groups into four disjoint roles with 251 meta, 250 probability-calibration, 250 cutoff and 250 evaluation groups. It draws 100 batches of 40 without replacement within each evaluation batch, retaining the class-conditional empirical pool while varying class counts. Different repetitions share examples. Alarm fractions are descriptive, rather than binomial estimates from 100 independent populations.

| Target low-DA fraction | JS alarm fraction | Mean BBSE estimate when available | Mean EM estimate when available |
|---|---:|---:|---:|
| 0.12 | 0.10 | 0.212 | 0.258 |
| 0.25 | 0.42 | 0.341 | 0.399 |
| 0.50 | 0.91 | 0.585 | 0.637 |

A smoothed ten-bin Jensen–Shannon threshold of 0.02662 was set at the 95th percentile of 200 calibration reference subsamples. Evaluation under approximately unchanged prevalence still alarmed in 10% of draws. The gate also uses per-example standardized distance from the meta split's mean classical score. This distance is a proxy derived from probability scores rather than a detection guarantee.

The source-only, candidate-only, shuffled source, length-only and structured validation AP scores were 0.231, 0.272, 0.236, 0.239 and 0.313 at 0.131 prevalence. This establishes predictive signal outside fully aligned source-candidate semantics. It does not isolate causal shortcuts. The paired text-only score was 0.282. The selected historical 0.358 model combines text and structural features. [Simulation](results/sarr-experiment.json) · [Controls](results/sarr-diagnostics.json)
