# Ablation study

| Contrast | Observation |
|---|---|
| Structural versus character features | Best structural validation AP 0.315 versus character TF–IDF validation AP 0.358. |
| Frozen versus two tuned upper layers | Frozen seed-17 held-out AP 0.574 versus 0.615 for tuned seed 17. The tuned model still trailed TF–IDF at 0.746. |
| Raw versus temperature-scaled tuned head | Both AP 0.615. Brier increased from 0.419 to 0.434 and log loss from 1.188 to 1.262. The operating point corresponds to the same ranking and observed coverage. |

The frozen comparison uses its own pre-scoring freeze record. The one-epoch budget and single matched seed limit causal claims about training depth or schedule. Training-set size, multitask objectives, acquisition budgets and routing ablations have no measured results.
