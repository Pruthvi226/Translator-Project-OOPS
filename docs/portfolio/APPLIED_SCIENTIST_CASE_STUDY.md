# Applied Scientist case study

FluentFlow estimates low translation quality from an English source and Hindi translation. The study separated supervised fit, hyperparameter selection, probability calibration and the publisher-held-out test at the source-group level. An exploratory replication compared a strong sparse baseline against pretrained multilingual cross-encoding and measured calibration and selective coverage. The research outputs use genuine human quality labels and the application publishes aggregate evidence in the Research Lab.

A product decision remains open. Ship the explorable evidence, then test provider-paired human judgments and end-to-end cost before enabling fallback or promoting a model. See the [manuscript](../research/RESEARCH_MANUSCRIPT.md), [acceptance matrix](../FINAL_ACCEPTANCE_MATRIX.md) and [technical interview preparation](INTERVIEW_PREPARATION.md).

SARR extended the study with a bounded neural tuning comparison, a four-way development split, shift-aware calibration, and measured routing replay. The strongest prior intervention improved Brier, the smaller interventions degraded it, and the 64-pair routing policy had worse tail latency than fixed NLLB. The Research Lab makes those trade-offs inspectable without presenting exploratory results as deployment validation.
