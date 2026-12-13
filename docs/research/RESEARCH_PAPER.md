# FluentFlow AI

## Calibrated uncertainty-aware adaptive multilingual translation under quality, latency and computational constraints

### Abstract

FluentFlow tests whether a cascade can exploit per-input variation in translation model quality. The first stage emits an English–Hindi candidate, after which a reference-free model estimates whether a second checkpoint will improve it. A development-only calibration and policy freeze separates routing decisions from the official FLORES-200 devtest outcomes. A historical direct-assessment experiment provides a separate measurement of human-labeled quality-estimation performance. The central empirical question is incremental quality at a matched escalation fraction, with full-population scoring and paired document-level uncertainty.

### Problem and related work

Quality estimation can flag an apparently weak translation even when a second system would make the same error. A useful escalation target therefore depends on both candidate models. Reference-free QE, reliability calibration and paid sequential cascades have precedent in translation and language modeling. The experiment studies their interaction under pinned translation systems, equal-count controls and grouped uncertainty. [Literature review](LITERATURE_REVIEW.md) · [Novelty verification](NOVELTY_VERIFICATION.md)

### Method

Let $q_M(x)$ and $q_N(x)$ be segment chrF++ for Marian and NLLB on an evaluation source. The binary training label is $\mathbf{1}[q_N(x)-q_M(x)\ge5]$. Inference uses the input and first-stage candidate. The model compares lengths, script, digit preservation and simple structural signals. The validation role selects among logistic and tree-based models. The calibration role estimates a Platt transform and a cutoff for the intended escalation fraction. A validation sweep tests whether adding ensemble probability dispersion improves gain. The frozen policy selects the second stage before its result is available to the policy. Offline replay uses both outputs for scoring after the decision.

Always-first and always-second provide fixed strategies. Matched random and source-length policies provide equal-count references. The oracle ranks by held-out reference gain and is an upper bound within that request count. The paired interval clusters by the publisher's article URL. This interval targets mean differences in the evaluated workload and carries no assumption of coverage under deployment shift.

### Data and experiments

The multilingual study uses the publisher's FLORES-200 dev and devtest partitions with aligned article metadata and a verified archive checksum. The historical IndicQE experiment uses a separate human low-DA target. Each benchmark artifact binds the data, pinned checkpoint, decoding and raw predictions. [Data](DATASET_CARDS.md) · [Hypotheses](RESEARCH_HYPOTHESES.md) · [Experimental results](EXPERIMENTAL_RESULTS.md) · [Statistical analysis](STATISTICAL_ANALYSIS.md)

### Results

On 1,012 English–Hindi candidate pairs, the frozen policy reached 40.02 mean segment chrF++ at 26.1% NLLB use. At the same use, random routing scored 36.78 in expectation and length routing scored 37.70. The paired gain over random was 3.24 points, with a 95% interval of [2.30, 4.18] across article resamples. Always-NLLB scored 52.17. The result supports selecting recipients when NLLB use is capped. Quality fell substantially compared with always-NLLB at this operating point. The validation winner was structural logistic with no active dispersion term. Platt calibration decreased log loss and slightly increased Brier loss on held-out inputs. [Primary and ablation results](EXPERIMENTAL_RESULTS.md)

The leave-domain-out development fits each improved on matched random reference scores in WikiNews, WikiBooks and WikiVoyage test cohorts. They remain within one benchmark and provider pair. Historical human-rated IndicQE shows that an adequacy ranking improvement can coexist with a high absolute risk among accepted translations. These experiments address different prediction targets.

In 32 real sequential requests per policy, the cascade used NLLB six times. Median latency fell to 931 ms from 2,269 ms for always-NLLB, and p95 increased to 4,903 ms from 4,164 ms. The Hindi-to-German transfer experiment exposed a large decline in useful-escalation prevalence and a Brier score of 0.512. Both results motivate explicit provider- and workload-specific validation before promoting a router.

### Error analysis, ethics and implications

Translation quality can affect access to public services and other high-consequence decisions. Script and number checks are shallow, and scores may be unreliable on unfamiliar language varieties or mixed-language content. A low probability of useful escalation can result when both systems perform poorly. Reporting this quantity as translation correctness would be misleading. Use diverse bilingual evaluation and appropriately licensed systems before product promotion. [Error analysis](ERROR_ANALYSIS.md) · [Limitations](LIMITATIONS.md) · [Production verification](PRODUCTION_VERIFICATION.md)

### Conclusion

The evidence should be interpreted jointly across ranking, calibration, full-cohort quality and cost. Any apparent proxy gain needs replication with fresh human-rated candidate pairs and independently measured sequential latency. [Results and acceptance](FINAL_RESEARCH_REPORT.md)
