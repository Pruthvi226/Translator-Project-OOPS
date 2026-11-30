# Selective prediction

A fixed grid of seven score thresholds is evaluated on 250 cutoff source groups. One-sided exact binomial upper bounds use a Bonferroni allocation over the thresholds and three budgets. This assumes representative independent evaluation units for the distribution where the bound is used. The experiment has one representative per source group and no conformal or shifted-population guarantee.

| Nominal budget | Chosen cutoff | Accepted on separate evaluation | Coverage | Observed low-DA among accepted |
|---|---:|---:|---:|---:|
| 5% | unavailable | 0/250 | 0% | undefined |
| 10% | unavailable | 0/250 | 0% | undefined |
| 20% | 0.30 | 235/250 | 94% | 10.2% |

The 20% cutoff's selection-split upper bound was 14.3%. Zero coverage is an abstention outcome with no estimate of selective risk. [Evidence](results/sarr-experiment.json)
