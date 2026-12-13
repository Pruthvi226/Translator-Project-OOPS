# FluentFlow research upgrade

The project asks whether a first-stage translation can reveal when a stronger model is worth a second inference. It treats quality, coverage and inference work as separate outcomes. The upgrade starts from the existing research branch, preserving the original Flask interface and production application history.

## Architecture

```mermaid
flowchart LR
  A[Source sentence] --> M[Marian translation]
  A --> F[Structural features]
  M --> F
  F --> Q[Calibrated estimate of NLLB benefit]
  Q --> P[Frozen escalation rule]
  P -->|Keep| O[Marian output]
  P -->|Escalate| N[NLLB translation]
  N --> R[NLLB output]
  O --> E[Offline scoring]
  R --> E
  S[FLORES reference] --> E
```

## Evidence and scope

The rebuilt IndicQE-APE experiment restored two exports and scored 1,019 held-out examples. Char TF–IDF logistic gained 0.0175 AP over the structural model, with a 95% interval of [0.0042, 0.0310]. Both models retained high observed risk among accepted translations. The historical 64-source COMTAIL cascade improved on the matched random mean while trailing always-NLLB in quality and p95. The contribution is an empirical evaluation of routing incremental gain.

The FLORES-200 benchmark scored 9,108 NLLB cases across nine directions, plus 2,024 Marian cases across English–Hindi and English–German. On the 1,012 paired Hindi cases, the frozen router scored 40.02 mean segment chrF++ versus 36.78 for matched random, with a paired improvement of [2.30, 4.18] points at 95% confidence. Always-NLLB scored 52.17. The tested switch rate of 26.1% therefore recovered some quality at a limited NLLB budget, with a substantial quality shortfall against always-NLLB.

Actual sequential inference on 32 warm local cases lowered median latency from 2,269 to 931 ms versus always-NLLB. P95 rose from 4,164 to 4,903 ms. The research policy stays offline because the replay and live run expose material quality and tail-latency trade-offs. The application displays the measured results in Research Lab and supports separate opt-in Marian and QE verification.

The 32,768-parameter LoRA pilot improved corpus chrF++ by 0.76 above frozen Marian. It was restored from an epoch checkpoint and tested over the complete Hindi holdout. A separate batch pilot increased throughput from 6.67 to 20.97 examples per second with a 0.08-point change in corpus chrF++. These effects address adaptation and throughput independently of the cascade.

Three leave-domain-out FLORES fits gave small, consistently positive gains over matched random. Transferring a Hindi-trained score to German yielded an AUC of 0.536 and Brier of 0.512 as useful escalation fell from 86.7% in training to 22.2% in German test. That degradation limits a general routing claim even though the compact German Marian checkpoint outscored NLLB on that direction.

## Portfolio assessment

| Dimension | Rating out of 10 | Evidence |
| --- | ---: | --- |
| Machine learning depth | 8 | Classical QE, historical XLM-R, calibration and genuine LoRA adaptation. |
| Mathematical foundations | 7 | Explicit conditional target, decision rule, paired estimand and role separation. |
| Research methodology | 8 | Real baselines, grouped split, pre-outcome freeze and negative quality-preservation finding. |
| Scientific novelty | 5 | Controlled empirical extension with established underlying methods. |
| Experimental results | 7 | Nine directions, 11,132 baseline predictions and matched routing, with incomplete human and COMET coverage. |
| Statistical rigor | 7 | Paired cluster bootstrap and scoped secondary contrasts. Independent replication remains open. |
| NLP expertise | 8 | Indic and European translation, multilingual checkpoints, adaptation and error slices. |
| Engineering quality | 8 | Native FastAPI, authenticated QE, offline dashboard and browser coverage. |
| Reproducibility | 8 | Pinned downloads, prediction digests, checkpoints and local restoration. Remote restoration remains open. |
| Interview readiness | 8 | Project-specific technical defense, leadership examples and traceable numerical claims. |

Overall internship portfolio assessment is **7.5/10**. The project supports a strong empirical defense of calibration, routing and negative results. A prospective bilingual study with held-out providers would be the most consequential missing evidence.

## Recoveries and negative findings

| Observation | Outcome |
| --- | --- |
| Native Windows QE decoded Hindi as the default code page | JSON reads now use byte input and let the JSON decoder handle Unicode. All prepared historical partitions matched after newline normalization. |
| The first GPU batch-size profile constrained throughput | Retained the completed prefix for a paired diagnostic and used batch size 64 for the standard comparison. |
| Platt calibration and probability dispersion | Platt improved log loss and worsened Brier compared with the raw logistic fit. The selected single model gave zero dispersion, so the frozen policy selected weight zero. |
| English–German transfer | The light model was stronger on German and the useful escalation prevalence shifted. A single Hindi calibration mapping failed to preserve probability quality. |
| Always-NLLB comparison | Lower median time came with lower quality and a higher sequential p95. |
| Browser setup stalled on first navigation | Installed the pinned Chromium and made app-flow assertions independent of the complete page load event and external font stylesheet. |

[Starting audit](INITIAL_AUDIT.md) · [Paper](RESEARCH_PAPER.md) · [Hypotheses](RESEARCH_HYPOTHESES.md) · [Dataset cards](DATASET_CARDS.md) · [Measured results](EXPERIMENTAL_RESULTS.md) · [Reproduction](REPRODUCIBILITY_REPORT.md) · [Acceptance matrix](FINAL_ACCEPTANCE_MATRIX.md)

[Multilingual quality](figures/flores-language-quality.png) · [GPU profiling](figures/flores-hindi-gpu-profile.png) · [Calibration and selection](figures/flores-calibration-selection.png) · [Policy intervals](figures/flores-policy-intervals.png) · [Heavy-model use](figures/flores-quality-heavy-use.png) · [Domain transfer](figures/flores-domain-transfer.png) · [Language transfer](figures/flores-language-transfer.png) · [Live latency](figures/flores-live-latency.png) · [LoRA learning curve](figures/flores-marian-adaptation.png)
