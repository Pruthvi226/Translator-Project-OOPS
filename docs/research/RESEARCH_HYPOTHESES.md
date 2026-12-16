# Research hypotheses

Can a calibrated, reference-free estimate of incremental translation benefit improve a cascade at a fixed escalation budget? The candidate-pair experiment uses Marian English–Hindi as the first stage and the pinned NLLB checkpoint as the second stage. The router sees the source and Marian output. A training label is positive when NLLB improves segment chrF++ by at least five points against a FLORES-200 reference. The archived human direct-assessment experiment is a separate task.

- H1. A structural candidate model will rank useful escalations above a source/candidate-length model on the development validation role.
- H2. Platt scaling on the calibration role will lower Brier loss on the official devtest role relative to raw model probabilities.
- H3. At the frozen policy's realized escalation fraction, expected mean segment chrF++ will improve over random allocation and a source-length ranker. The paired interval uses article-level resampling. Report always-Marian and always-NLLB alongside the matched comparisons.
- H4. Ensemble dispersion can improve routing at the same request count. The validation sweep includes zero weight. A zero selection or a single-fit model gives an inactive uncertainty term.

Document and exact normalized English duplicates are separated across development roles. Devtest rows overlapping development by exact normalized source or article URL are excluded from the routing analysis. Baseline inference retains the full publisher devtest split. The routing study makes an exploratory proxy-quality claim. FLORES-200 was used in the NLLB release methodology, so this is a held-out split for routing development and does not independently establish absence of pretraining exposure.
