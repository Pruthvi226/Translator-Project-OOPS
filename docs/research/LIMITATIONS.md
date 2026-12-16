# Limitations

- The human-labeled study concerns English–Hindi, whereas the multilingual reference benchmark measures aggregate translation quality. Human QE transfer and automatic quality transfer are distinct outcomes.
- chrF++ rewards character and word overlap. It can miss adequacy errors including incorrect entities, omitted negation and plausible paraphrases. All route gains are proxy gains until assessed by qualified bilingual reviewers.
- FLORES-200 is public and appears in NLLB's release evaluation. Grouping and exact development exclusion protect the router split. They do not establish model-pretraining independence.
- Model calls and batch generation timings are workload-dependent. Cloud cost, live end-to-end latency, queueing and energy need separate measurement.
- The study's quantile threshold targets an observed calibration workload. Its realized escalation rate, selective risk and calibration can shift in deployment. No formal conformal guarantee is claimed.
- Cold loading uses an existing local weight cache. The first-request measurement excludes public checkpoint downloads.
- Native multimodal smoke and prior retrieval fixture verification establish functional behavior. Dedicated licensed speech, OCR and retrieval quality benchmarks remain separate work.

[Prior distribution-shift analysis](DISTRIBUTION_SHIFT_ANALYSIS.md) · [Evaluation integrity](EVALUATION_INTEGRITY.md)
