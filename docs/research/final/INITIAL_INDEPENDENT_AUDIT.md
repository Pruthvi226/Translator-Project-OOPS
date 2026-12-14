# Independent audit and evidence boundary

**Audit date:** 2026-12-14
**Continuation base:** `ab0b9ed` on `upgrade/fluentflow-final-research-production`
**Master reference:** `3258661` (not modified)

## Historical result reproduction

`python -m research.verify_artifacts` recomputed the English-to-Hindi FLORES devtest figures from the prediction artifacts: 1,012 segments, 281 article groups, no duplicate/excluded records in the audit join, Marian chrF++ 31.354, NLLB 52.166, the stored cascade 40.022, and NLLB escalation fraction 0.261. The recomputed paired article-cluster bootstrap interval for the router minus matched random is [2.304, 4.179] chrF++ points. The stored adapted Marian aggregate recomputes to 32.086. These are historical results: this cohort informed prior work and is not confirmatory evidence here.

The historical audit script checks the aggregate metric and paired interval. It does not independently rerun model inference, establish independence from all training data, or verify the original test-selection history. Existing reported latency was measured on a small, serial 32-input sample and its p95 was higher for the cascade. Existing quality estimation uses human-rated candidate rows but does not validate the current paired model-benefit target.

## New external evaluation

The continuation froze WMT24 General MT v1.1 `refA` before scoring. The archive digest is `e3888e7ca723068d3439f97c952e60cdf10f3fe59990f9c11b0fe20107a7bb45`. After exact normalized-source overlap removal against available FLORES dev and devtest sources, the frozen manifest contains 997 examples in each direction and 170 document groups. Per-direction and combined hashes are in `research-data/final-wmt24/dataset.json` (local raw data is not committed). The outcome metric, direction, model outputs, decision policy, policy code and inference code were frozen in `research-runs/final/evaluation-freeze.json` before the external evaluator ran.

SacreBLEU used version 2.6.0, mixed case, effective order, chrF character order 6 and word order 2; BLEU used `13a` tokenization and exponential smoothing. The primary statistic is mean segment chrF++, with paired document-cluster bootstrap intervals relative to standalone FP16 NLLB. A two-point lower-bound margin was specified before evaluation. Failed translations were retained as empty hypotheses. The archived reports record any generation failure count.

## Scope and limitations of the audit

- Two English-to-target directions are represented; this is not broad multilingual validation.
- The source overlap filter is exact normalized string matching; it cannot detect paraphrase, article-level, or pretraining overlap.
- WMT24 is external to the historical FLORES evaluation cohort but the released checkpoint's pretraining provenance is not fully auditable.
- The external benefit policy is frozen. It is not a human-validated quality gate, and chrF++ is a reference-based proxy.
- COMET scoring and blinded human judgments were not completed. Their absence must not be described as positive or negative evidence.
- Local aggregate/per-segment predictions and weights are excluded from version control. This audit records hashes rather than distributing raw predictions.
- The promotion service intentionally fails closed without provenance-bearing evidence for quality, latency, compute, human risk, per-language checks, recovery, license, security and monitoring.
