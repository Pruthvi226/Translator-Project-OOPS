# Research acceptance matrix

| Requirement | Status | Evidence and boundary |
| --- | --- | --- |
| Scientific problem | PASS | [Hypotheses](RESEARCH_HYPOTHESES.md) define incremental translation benefit and a paired comparison. |
| Literature and novelty | PASS | [Published source matrix](LITERATURE_REVIEW.md) and [novelty analysis](NOVELTY_VERIFICATION.md) place the method within established cascades and calibration. |
| Data preparation | PASS | [Cards](DATASET_CARDS.md) and [IndicQE recheck](results/indicqe-windows-recheck.json) document public releases, group roles and source lineage. |
| Human-rated QE training | PASS | Both classical exports were rebuilt and independently rescored. [Recheck](results/indicqe-windows-recheck.json) |
| Multilingual baselines | PARTIAL | [Pinned FLORES execution](results/flores-benchmark.json) includes paired English–Hindi generation. COMET and a second baseline for each direction remain open. |
| Translation adaptation | PASS | [Rank-eight Marian run](EXPERIMENTAL_RESULTS.md) with checksum-verified epoch restoration. Seed and training-size sensitivity remain open. |
| Statistical validation | PASS | Primary routing and historical QE differences have paired cluster intervals. Secondary and domain comparisons are exploratory. [Analysis](STATISTICAL_ANALYSIS.md) |
| Ablations | PARTIAL | [Measured feature, calibration, routing and prior XLM-R/SARR ablations](ABLATION_STUDY.md). Semantic embeddings and provider transfer remain open. |
| Matched-budget routing | PASS | Frozen English–Hindi replay improved over the matched model-call comparator. Costs are described by measured calls and workload timing. [Results](EXPERIMENTAL_RESULTS.md) |
| Quality preservation against always-NLLB | FAIL | At 26.1% heavy-model use, the frozen route lost 12.14 mean segment chrF++ points against always-NLLB. [Results](EXPERIMENTAL_RESULTS.md) |
| Generalization | PARTIAL | [Three leave-domain-out tests](results/flores-domain-transfer.json) and [a held-out language and Marian variant](results/flores-language-transfer.json) within FLORES. Independent corpus replication remains open. |
| Local engineering and application | PASS | Python, frontend, Chromium and native provider/quality checks passed. [Local verification](PRODUCTION_VERIFICATION.md) |
| Live research policy promotion | PARTIAL | Offline app dashboard and local provider/quality verification. The new routing policy requires quality preservation and independent human evaluation before promotion. |
| Deployment and production load | BLOCKED | No authorized hosted environment and live credentialed fallback pair were available for this run. Prior branch container checks remain documented. [Production gates](../FINAL_ACCEPTANCE_MATRIX.md) |
| Reproducibility | PARTIAL | Local classical restoration and [one-command profiles](REPRODUCIBILITY_REPORT.md). Remote checkpoint restoration remains open. |
| Multimodal accuracy and RAG | PARTIAL | [Prior native smoke](../VERIFICATION.md) supports functional paths. Independent accuracy corpora and retrieval judgments remain open. |
| Robustness | PARTIAL | [Automatic error slices](ERROR_ANALYSIS.md) cover long and numeric examples. Controlled code mixing, spelling and entity perturbation remain open. |
| Documentation and interview | PASS | [Paper](RESEARCH_PAPER.md), [interview guide](APPLIED_SCIENCE_INTERVIEW_GUIDE.md) and [resume points](RESUME_POINTS.md). |
