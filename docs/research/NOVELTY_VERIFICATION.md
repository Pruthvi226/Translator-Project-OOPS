# Novelty verification

The contribution is an empirical systems study. The source/candidate QE model, probability calibration, sequential inference, risk–coverage analysis and ensemble dispersion all have established precedents. The question specific to this study is whether a reference-free estimate of **incremental** translation gain improves choices between pinned models on a fixed multilingual workload, and whether the routing outcomes justify paying for the first model on every input.

| Precedent | Relationship |
| --- | --- |
| COMET and CometKiwi | Human-judgment grounding motivates quality prediction. The new cascade label instead measures incremental automatic reference overlap for a fixed provider pair. |
| FrugalGPT and RouteLLM | Established cost-aware cascades and strong/weak routing. This study observes a first-stage translation and charges both model calls on escalation. |
| Confidence calibration and conformal risk control | Platt and isotonic transformations are standard. Grouped empirical confidence intervals quantify observed variation under the study's sampling model. |
| NLLB and IndicTrans2 | Strong established translation systems motivate a controlled comparison by direction. The checkpoints and underlying training methods remain attributable to their authors. |

[Verified bibliography and method matrix](LITERATURE_REVIEW.md) · [Prior novelty analysis](NOVELTY_ANALYSIS.md) · [New hypotheses](RESEARCH_HYPOTHESES.md)
