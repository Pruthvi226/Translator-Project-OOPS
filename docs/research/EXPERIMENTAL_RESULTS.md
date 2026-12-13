# Experimental results

## Historical human QE cohort reproduced on Windows

The 7,697-candidate prepared dataset reproduced the historical split counts. A fresh char TF–IDF logistic fit selected regularization $C=1$ with validation AP 0.3576. The archived fit selected the same model with AP 0.3580. Exact platform-specific checkpoint hashes differ. The rebuilt checkpoint digests were independently checked before the new process restored and rescored the held-out partition.

| Restored model | Held-out AP | ROC-AUC | Brier | Log loss | Coverage | Low-DA fraction among accepted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Structural logistic | 0.7278 | 0.6409 | 0.3731 | 1.1087 | 67.0% | 47.6% |
| Char TF–IDF logistic | 0.7453 | 0.6601 | 0.3729 | 1.1039 | 67.5% | 46.9% |

Paired AP gain was 0.0175 (2.4% relative), with a 95% source-group bootstrap interval of [0.0042, 0.0310] from 3,000 valid resamples. This recheck reused the historical test cohort and computed both scores from the rebuilt exports. The absolute accepted low-DA fraction remains high. [Aggregate recheck](results/indicqe-windows-recheck.json)

## Prior COMTAIL paired translation experiment

The previous research branch used 64 reference-bearing paired translations. The exploratory QE policy scored 49.20 mean segment chrF++ versus 46.05 for matched random, 35.99 for always-Marian and 59.77 for always-NLLB. Its warmed replay p95 was 2,022 ms versus 1,395 ms for always-NLLB. [Historical routing report](ROUTING_EVALUATION.md) · [Aggregate evidence](results/sarr-routing.json)

## FLORES-200 paired English–Hindi cascade

Development used 593 training, 197 validation and 207 calibration sentences. Devtest had 1,012 sentences across 281 article groups. The exact normalized source and article overlap checks found zero shared rows. In 83.5% of devtest examples, switching from Marian to NLLB gained at least five chrF++ points. Structural logistic scored 0.9241 AP and 0.7006 ROC-AUC for that event. [Benchmark and freeze](results/flores-benchmark.json)

| Probability model | AP | ROC-AUC | Brier | Log loss |
| --- | ---: | ---: | ---: | ---: |
| Training prevalence | 0.8350 | 0.5000 | 0.1388 | 0.4520 |
| Raw logistic | 0.9241 | 0.7006 | 0.1298 | 0.4235 |
| Platt calibrated | 0.9241 | 0.7006 | 0.1304 | 0.4176 |
| Isotonic | 0.9064 | 0.6881 | 0.1365 | 0.7613 |

| Policy | Mean segment chrF++ | NLLB use | Total calls per input |
| --- | ---: | ---: | ---: |
| Always Marian | 31.35 | 0.0% | 1.000 |
| Matched random expectation | 36.78 | 26.1% | 1.261 |
| Matched source length | 37.70 | 26.1% | 1.261 |
| Matched score without dispersion | 40.02 | 26.1% | 1.261 |
| Development-frozen cascade | 40.02 | 26.1% | 1.261 |
| Reference oracle at matched count | 42.52 | 26.1% | 1.261 |
| Always NLLB | 52.17 | 100.0% | 1.000 |

The cascade gained 3.24 points (8.8%) over matched random, with a paired article-level 95% interval of [2.30, 4.18]. It gained 2.32 points over the matched length point estimate. It used 73.9% fewer NLLB calls than always-NLLB and lost 12.14 points (23.3%) of mean segment chrF++. The matched oracle also trailed always-NLLB at this escalation count. These data support targeting scarce second-stage calls and undermine the quality-preservation hypothesis at this operating point.

## Leave-domain-out routing

Each exploratory fit excluded one wiki domain from both training and calibration, then applied the separately frozen cutoff to that domain's publisher devtest examples. The domains share the FLORES translation and annotation pipeline.

| Held-out domain | Test n | AP | NLLB use | chrF++ gain vs. matched random | Article-bootstrap 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: |
| WikiBooks | 351 | 0.9098 | 35.0% | +3.35 | [1.79, 4.96] |
| WikiNews | 341 | 0.9267 | 24.6% | +3.27 | [1.65, 4.94] |
| WikiVoyage | 320 | 0.9402 | 25.0% | +3.33 | [1.79, 4.91] |

[Domain transfer artifact](results/flores-domain-transfer.json)

## Batch throughput pilot

On the same 384 English–Hindi development sentences with the same Marian checkpoint and decoder configuration, batch size 64 increased observed throughput from 6.67 to 20.97 examples/s (3.14×). Corpus chrF++ changed from 32.659 to 32.577. Exactly 97.9% of the hypotheses matched. The timings come from two sequential workstation runs and describe throughput, with batch-dependent numerical differences in FP16. [Batch pilot artifact](results/flores-batch-pilot.json)

## Multilingual generation

Every row uses 1,012 FLORES-200 devtest examples, greedy decoding and a maximum batch of 64. All predictions were nonempty. Metrics include every input. The release uses SacreBLEU 2.6.0 with the 13a tokenizer. chrF and chrF++ use six character orders and zero or two word orders, respectively. The language directions share parallel articles.

| Direction | Model | BLEU | chrF | chrF++ | Batch p95 (ms) | Examples/s |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| English → Hindi | Marian | 11.76 | 32.47 | 31.33 | 3,176 | 24.88 |
| English → Hindi | NLLB | 28.81 | 54.76 | 52.66 | 8,789 | 11.35 |
| Hindi → English | NLLB | 38.32 | 63.88 | 61.98 | 5,737 | 13.24 |
| English → Telugu | NLLB | 18.19 | 54.05 | 49.74 | 9,969 | 8.67 |
| Telugu → English | NLLB | 36.43 | 62.26 | 60.31 | 8,405 | 13.15 |
| English → Tamil | NLLB | 14.60 | 53.79 | 48.25 | 8,754 | 9.20 |
| English → Bengali | NLLB | 15.45 | 49.88 | 45.66 | 7,762 | 11.09 |
| English → German | Marian | 34.41 | 62.59 | 60.01 | 3,333 | 24.34 |
| English → German | NLLB | 32.31 | 59.92 | 57.41 | 5,765 | 13.74 |
| English → French | NLLB | 45.11 | 67.10 | 65.25 | 6,360 | 13.05 |
| English → Spanish | NLLB | 26.06 | 54.13 | 51.88 | 5,248 | 14.93 |

NLLB has 615,073,792 parameters. Marian English–Hindi has 76,381,184. Peak allocated CUDA memory for the paired English–Hindi runs was 1.91 GiB for NLLB and 0.35 GiB for Marian. The JSON records model files, decoding parameters, prediction hashes, metric signatures, cold loads and per-session memory samples. [Validated aggregates](results/flores-benchmark.json) · [Language figures](figures/flores-language-quality.png)

## Marian English–Hindi adaptation

The pilot trained 32,768 rank-eight adapter parameters in the final two decoder cross-attention layers. It used 593 training and 197 validation sentences, two epochs and seed 17. Validation token loss fell from 3.1287 to 3.1124 between epochs. The second epoch checkpoint was checksum-verified and loaded in a new process before evaluating devtest. Corpus BLEU moved from 11.76 to 11.85 and chrF++ moved from 31.33 to 32.09. Paired mean segment chrF++ gained 0.75, with an article-bootstrap 95% interval of [0.39, 1.12]. This is a small one-seed adaptation effect and remains far below the NLLB reference scores. [Adaptation record](results/flores-benchmark.json) · [Learning curve](figures/flores-marian-adaptation.png)

## Transfer from Hindi to German

A length-only model was trained and calibrated on English–Hindi and applied to 1,012 English–German test pairs with the cutoff fixed. The useful-NLLB rate shifted from 86.7% in training to 22.2% in German. The German transfer AP was 0.2674, AUC was 0.5356 and Brier was 0.5121. It escalated 2.7% of inputs and attained 60.24 mean segment chrF++, compared with 60.08 for always-Marian and 57.47 for always-NLLB. The difference versus matched random was +0.23 [0.05, 0.45]. The small absolute gain coexists with poor ranking and probability calibration. The change in language also changes the light checkpoint, so this comparison combines both forms of shift. [Transfer artifact](results/flores-language-transfer.json)

## Actual sequential inference

The benchmark ran three policies on the same deterministic 32-input English–Hindi sample. Both checkpoints were warm and resident on one RTX 3050 Laptop GPU. The cascade ran the first model and estimated gain before making any NLLB call. The timings include tokenization, decoding and routing computation, with no service queue or network.

| Policy | Mean segment chrF++ | NLLB calls | Median (ms) | P95 (ms) |
| --- | ---: | ---: | ---: | ---: |
| Always Marian | 32.59 | 0 | 853 | 1,762 |
| Always NLLB | 54.55 | 32 | 2,269 | 4,164 |
| Frozen cascade | 40.12 | 6 | 931 | 4,903 |

All requests returned nonempty text. Against always-NLLB, the cascade lowered median time by 59.0% and raised p95 by 17.8%. It also scored 14.43 points lower on the timed subset. Aggregate peak CUDA allocation was 1.31 GiB with both models resident. These timings quantify the sequential tail trade-off. The 32-input sample is small for a p95 estimate. [Measured aggregate](results/flores-benchmark.json) · [Latency figure](figures/flores-live-latency.png)
