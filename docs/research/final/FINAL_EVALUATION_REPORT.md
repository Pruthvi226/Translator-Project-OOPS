# Final evaluation report: frozen WMT24 replication

## Protocol

The primary evaluation uses WMT24 General MT v1.1, one reference (`refA`), 997 English source segments and 170 document groups for each of English-to-Hindi and English-to-German. The archive SHA-256 is `e3888e7ca723068d3439f97c952e60cdf10f3fe59990f9c11b0fe20107a7bb45`. Exact normalized source strings shared with available FLORES dev/devtest data were excluded. Protocol and model outputs were frozen before scoring. The detailed manifest and hashes are in `research-data/final-wmt24/dataset.json` and `research-runs/final/evaluation-freeze.json` (local ignored artifacts).

Scores are mean segment chrF++ (SacreBLEU 2.6.0; mixed case, effective order, char order 6, word order 2). The reported interval is a paired bootstrap over document groups. `noninferior` means only that the observed lower endpoint is above the prespecified -2 chrF++ point proxy margin versus standalone FP16 NLLB. It is not a human adequacy guarantee.

## Main results

| Direction | Always Marian | Always NLLB | Frozen source-only policy | NLLB calls | Difference from NLLB (95% document bootstrap interval) | Proxy NI |
|---|---:|---:|---:|---:|---:|:---:|
| en-de | 49.55 | 43.53 | 45.80 | 523/997 (52.5%) | +2.27 [ +1.70, +2.87 ] | Yes |
| en-hi | 27.99 | 43.46 | 37.58 | 523/997 (52.5%) | -5.88 [ -6.74, -5.10 ] | No |

The equally budgeted length baseline scores 46.05 for en-de (450 calls) and 36.36 for en-hi (450 calls). The sequential policy scores 46.13 and 39.59 respectively, with 628 and 661 heavy calls. Sequential en-hi remains 3.87 points below standalone NLLB (95% interval [-4.51, -3.29]). Uncertainty-spread variants do not rescue noninferiority. The exact-gain oracle requires about 49.9% NLLB calls to meet the two-point margin for en-hi; this is an unattainable diagnostic because it observes the references and realized outputs.

At the source-only policy's realized 52.5% heavy-call count, its point estimate exceeds an equal-count random allocation by 0.27 chrF++ on en-de and 1.42 on en-hi. These gains over random do not change the Hindi result relative to always-NLLB, and are not presented as human-quality effects.

The external result reverses the relative ranking of the two model families by direction: Marian is ahead of NLLB on en-de chrF++, while NLLB is well ahead on en-hi. This cautions against pooling language pairs and is consistent with direction-specific promotion gates. The learned benefit policy does not satisfy the Hindi proxy-quality requirement at the frozen budget.

## Runtime measurements

On a GeForce RTX 3050 6GB laptop GPU, 96 warm, randomized, serial WMT en-hi requests gave median / p95 times of 2.40 / 10.30 seconds for standalone NLLB, 1.75 / 6.25 seconds for source-only routing, and 2.42 / 12.55 seconds for the sequential cascade. The source-only policy made 56 heavy calls and had mean chrF++ 40.71 on this runtime sample; sequential made 66 heavy calls, had mean chrF++ 42.05, and showed no tail-latency improvement over standalone NLLB. One standalone-heavy request returned empty output. This small local sample is not a service SLO, concurrency test or stable p95 estimate.

A separate 64-request FLORES dev en-hi comparison measured CTranslate2 INT8 NLLB at median 1.13 seconds and p95 1.83 seconds versus FP16 Hugging Face NLLB at 2.83 and 4.57 seconds. Mean chrF++ on this small sample was 54.85 vs 54.60. The PyTorch peak-allocation statistic excludes the optimized engine; do not use it to claim a memory reduction. This is a runtime pilot on development data, not part of the external WMT quality result.

## Other completed evidence

- Historical FLORES results were independently recomputed: 1,012 English-to-Hindi examples and 281 article groups; the previous router/random paired article bootstrap interval is [2.30, 4.18]. See `INITIAL_INDEPENDENT_AUDIT.md`.
- Two additional LoRA seeds (29 and 43) each complete two epochs on 1,012 training examples. Their standalone chrF++ values are 32.02 and 32.00, versus 32.09 for the already-reported seed. No seed demonstrates an improvement over the earlier adapted aggregate, and the WMT external model comparison does not use these adapters.
- A fresh process restored seed 29's adapter into a clean directory, verified its checkpoint SHA-256, and exactly regenerated all 64 sampled predictions. This is a local checkpoint-restoration check, not a remote-host or production recovery exercise.
- A blinded review packet was prepared for 200 source items (100 per direction), with 389 distinct candidate strings and a separate analyst key. No human ratings have been collected.
- COMET scoring was not completed: the local COMET dependency files returned Windows access-denied errors to the Python environment. No COMET values are claimed.
- A QE feature ablation did not improve the historical char TF-IDF average precision (0.7453); the hybrid reached 0.7395. This is a negative exploratory result, not evidence for translation-risk control.
- Remote-host restoration and deployment paths have not been validated end to end.

## Decision

Do not promote adaptive routing for production. English-to-Hindi fails the prespecified automatic-metric noninferiority criterion. Human risk review, independent target-language validation, concurrent load and recovery checks, production-license provenance, and operational rollback evidence are missing. The German result is an interesting benchmark outcome but does not establish human quality or production readiness. The app's promotion endpoint reports the missing gates and cannot enable routing from absent evidence.

The supported contribution is an empirical systems replication: measure the direction-dependent incremental-benefit frontier and the cost of acquiring light-model outputs under source-only and sequential information constraints. It is not a new general-purpose routing algorithm or a calibrated risk guarantee.
