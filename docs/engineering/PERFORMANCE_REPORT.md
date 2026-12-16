# Performance report

| Workload | Measurement scope | n | p50 | p95 | p99 |
|---|---|---:|---:|---:|---:|
| Authenticated structural QE | Local FastAPI TestClient and SQLite, 20 warm-ups, serial | 300 | 4.90 ms | 6.20 ms | 8.22 ms |
| NLLB English–Hindi generation | Local Tesla T4, FP16, batch size 1, one warm-up | 64 | 335.87 ms | 1,176.15 ms | 1,392.69 ms |

The 615,073,792-parameter NLLB checkpoint generated translations at 2.17 candidates/second with 1.17 GiB peak CUDA allocation. SacreBLEU was 41.36 and chrF++ was 62.91. Decode used greedy search, a 256-token input limit and up to 128 new tokens. The deterministic hash-ranked sample excluded exact normalized English sources in the QE data. This is a small COMTAIL reference benchmark of one research-only model. No paid provider was used. [Local API measurements](../research/results/local-api.json) · [NLLB report and metric signatures](../research/results/generation.json) · [NLLB model and license](https://huggingface.co/facebook/nllb-200-distilled-600M)

Container CI builds both images and runs OCR plus Compose smoke tests. Hosted latency, measured API-provider prices, concurrent saturation, and production tail-latency targets are pending. [Container CI evidence](https://github.com/Pruthvi226/Translator-Project-OOPS/actions/runs/46361255999)

The matched replay separates Marian and NLLB warmed generation time on a T4. Routing had 263 ms p50 and 2,022 ms p95, compared with 527 ms and 1,395 ms for always-NLLB. These sequential time estimates omit QE and serving overhead. [Matched benchmark](../research/ROUTING_EVALUATION.md)

## Production preparation measurements

The native local translation smoke used the pinned Marian CPU checkpoint and real FastAPI endpoints with an isolated SQLite database. One request included first model load, at 14.10 seconds. The multiline warm request took 350.00 ms. Whole-process peak RSS was 1,218,512 KiB and the first genuine sparse QE request took 81.18 ms inside the API. Two requests cannot estimate a live p95 or p99. [Genuine inference evidence](evidence/marian-smoke.json)

The separate native infrastructure benchmark used a mocked provider, real SQLite/authentication and five real Tesseract reads of a synthetic image. The single-request translation p50/p95/p99 was 17.05/23.37/24.85 ms. Four concurrent requests gave 64.01/113.91/146.04 ms across 30 samples per setting with zero HTTP errors. OCR p50 was 128.60 ms. Readiness p50 was 2.01 ms and native startup excluding imports was 146.21 ms. Whole-process peak RSS was 158,044 KiB. These are TestClient measurements on the Kaggle host and omit the network, production database and provider overhead. [Mocked infrastructure and real OCR evidence](evidence/native-runtime.json)

A separate cold native Marian run completed synthetic image OCR and Hindi translation in 10.98 seconds, including model load. The subsequent two-line TXT translation and DOCX download took 496.93 ms end to end in TestClient. [Native multimodal evidence](evidence/marian-multimodal.json)
