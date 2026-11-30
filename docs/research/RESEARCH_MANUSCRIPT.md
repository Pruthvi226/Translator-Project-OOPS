# Uncertainty-Aware Multilingual Translation Quality Estimation and Adaptive Model Routing for Resource-Efficient Neural Machine Translation

## Abstract

We evaluate reference-free English–Hindi translation quality estimation on human direct assessments from IndicQE-APE. A character TF–IDF logistic classifier achieved 0.746 average precision on 1,019 publisher-held-out candidates. One-epoch adaptation of two XLM-R layers achieved 0.615, a paired difference of −0.131 (95% source-group bootstrap interval [−0.164, −0.096]). Calibration on development increased held-out probability error. A substantial shift in the prevalence of low DA highlights the need for deployment-specific validation. The routing experiment remains open pending matched human judgments.

## Introduction and related work

Candidate-level quality scoring could screen a lightweight translation and request another translation when the expected benefit justifies its cost. Multilingual QE, uncertainty-aware COMET, cascade routing and conformal risk control already address parts of this problem. This study asks whether an English–Hindi QE signal is reliable enough to support the proposed decision. The [literature matrix](LITERATURE_REVIEW.md) compares the closest methods and their assumptions.

## Problem and hypotheses

Given source and candidate only, predict whether standardized publisher DA is below −0.5. We hypothesized that multilingual adaptation would improve precision–recall discrimination and that temperature scaling would improve probability reliability. The separate routing hypothesis requires matching both candidate outcomes for each source and charging actual sequential inference cost. See [losses and policy](MATHEMATICAL_FORMULATION.md).

```mermaid
flowchart LR
    D[Publisher data] --> G[Source grouping]
    G --> R[Train and validation]
    G --> C[Calibration split]
    G --> T[Publisher-held-out split]
    R --> M[Fitted QE]
    C --> M
    M --> F[Frozen hashes and protocol]
    F --> E[Paired evaluation]
    T --> E
    E --> L[Research Lab aggregates]
```

## Data and experimental protocol

The pinned IndicQE-APE revision supplies WMT-linked human DA. The model development partitions have 4,675 train, 1,001 validation and 1,002 calibration rows. The publisher test retains 1,019 rows. Normalized and near-matching source groups exclude one overlapping development row. Fit transformations on training only. Use validation AP for logistic regularization and baseline selection, and calibration data for probability calibration and operating thresholds. Seed 17 was preselected for the held-out neural comparison. Other tuned seeds support development sensitivity. [Dataset](DATASET_REPORT.md) · [Protocol](EXPERIMENT_PROTOCOL.md)

## Results and statistics

The selected sparse model beat the partially tuned XLM-R model on primary held-out AP, Brier and area under the risk–coverage curve. The frozen encoder reached 0.574 AP. The primary paired interval excludes the positive minimum practical gain. At their calibration-selected operating points, both models accepted substantial fractions of low-DA test candidates. This operating result rules out using these thresholds as reliability guarantees. [Model comparison](MODEL_COMPARISON.md) · [Statistics](STATISTICAL_ANALYSIS.md) · [Ablations](ABLATION_STUDY.md)

## Error analysis and efficiency

Post-hoc domain and proxy slices show wider gaps on long and mixed-script candidates. These overlapping slices use aggregate diagnostics and do not identify the cause of mistranslation. The tuned XLM-R runs took 64–72 seconds per session and used about 1.40 GiB of peak allocated CUDA memory on a single T4 per run. The performance report treats local API and research generation benchmarks as separate workloads. [Error analysis](ERROR_ANALYSIS.md) · [Performance](../engineering/PERFORMANCE_REPORT.md)

## Ethics and limitations

DA reflects the benchmark annotators. It may underrepresent informal register, code-mixing or regional Hindi. No independent reviewers were recruited. The candidate provider and document metadata are incomplete and WMT lineage limits external independence. One epoch and one tuned depth limit the model comparison. The corpus-level reference benchmark has a different outcome from segment-level human ratings. Routing cost savings, regression and causal provider robustness remain unmeasured.

## Conclusion

Validation-selected character logistic QE outperformed the tested one-epoch XLM-R variant. Both models require external validation before their scores can drive a reliability decision. A future matched bilingual study can test whether deferring translations improves quality enough to justify its cost.

## References

The [literature matrix](LITERATURE_REVIEW.md) links the official proceedings and explains their relationship to this study. [Reproduction commands](REPRODUCIBILITY.md) and [aggregate artifacts](MODEL_COMPARISON.md) accompany the manuscript.

![Held-out precision–recall, reliability and risk–coverage curves](results/qe-curves.png)

## Extension: shift-aware reliability and routing

A development-only study evaluates SARR after the earlier held-out labels were inspected. The optimizer used a bounded XLM-R schedule and improved development AP, with the sparse classifier remaining the validation reference. Four disjoint groups of roles support fusion fitting, recalibration, risk cutoff selection and exploratory comparison. Prior correction helped under the strongest simulated shift and degraded Brier under milder scenarios. Larger shifts were easier to detect, although their score histograms could not establish a causal shift type. The dynamic gate's paired calibration effect was small and inconclusive. Conservative selection produced no coverage at two of three budgets.

Matched records from Marian and NLLB show an automatic-metric trade-off. Classical QE escalation selected better candidates than matched random escalation on average, with worse p95 than always using NLLB. The experiment did not estimate human quality improvement or paid compute savings. See [evaluation integrity](EVALUATION_INTEGRITY.md), [novelty](NOVELTY_ANALYSIS.md), [fusion](FUSION_EXPERIMENTS.md), [calibration](CALIBRATION_ANALYSIS.md), [selection](SELECTIVE_PREDICTION.md), and [routing](ROUTING_EVALUATION.md).

![SARR exploratory calibration, selective coverage and routing trade-offs](results/sarr-summary.png)
