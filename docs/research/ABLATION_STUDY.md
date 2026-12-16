# Ablation study

## FLORES-200 development routing

| Features and fit | Validation AP |
| --- | ---: |
| Constant event prevalence | 0.8832 |
| Source and candidate lengths, logistic | 0.9456 |
| Length plus structural features, logistic | 0.9555 |
| Structural random forest, three fits | 0.9480 |
| Structural histogram boosting, three fits | 0.9487 |

Feature expansion added 0.0099 validation AP over length-only logistic. Logistic was selected ahead of the tree ensembles. Dispersion weight candidates 0, 0.5, 1 and 2 tied because the selected model has a single fit. Validation therefore froze weight zero. This does not test whether dispersion from multiple independently trained high-quality classifiers would improve routing. [Experiment results](EXPERIMENTAL_RESULTS.md)

| Contrast | Observation |
|---|---|
| Structural versus character features | Best structural validation AP 0.315 versus character TF–IDF validation AP 0.358. |
| Frozen versus two tuned upper layers | Frozen seed-17 held-out AP 0.574 versus 0.615 for tuned seed 17. The tuned model still trailed TF–IDF at 0.746. |
| Raw versus temperature-scaled tuned head | Both AP 0.615. Brier increased from 0.419 to 0.434 and log loss from 1.188 to 1.262. The operating point corresponds to the same ranking and observed coverage. |

The frozen comparison uses its own pre-scoring freeze record. The one-epoch budget and single matched seed limit causal claims about training depth or schedule. Training-set size, multitask objectives, acquisition budgets and routing ablations have no measured results.

## Post-hoc calibration sensitivity

| Seed-17 prediction | AP | Brier | Log loss |
|---|---:|---:|---:|
| Raw | 0.615 | 0.419 | 1.188 |
| Temperature | 0.615 | 0.434 | 1.262 |
| Platt | 0.615 | 0.430 | 1.267 |
| Isotonic | 0.599 | 0.427 | 1.494 |

The additional maps were fitted to the calibration partition and explored after the primary results were available. All three calibrated variants increased held-out Brier and log loss relative to the raw model. Isotonic created tied scores, which changed AP. The primary artifact and threshold selection remain the frozen temperature-scaled run. [Sensitivity data](results/slices.json)

## SARR development ablations

The calibrated gate reached 0.327 AP and 0.0983 Brier. Removing the score-distance feature lowered AP to 0.310, while removing disagreement left AP essentially unchanged. A fixed mixture selected on the meta split reached 0.302 AP. Routing surcharge and recheck ablations traded quality, coverage and sequential cost without establishing a supervised human preference gain. [Fusion variants](FUSION_EXPERIMENTS.md) · [Routing variants](ROUTING_EVALUATION.md)
