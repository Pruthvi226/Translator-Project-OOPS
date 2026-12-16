# Routing evaluation

Marian and NLLB generated one candidate each for 64 deterministically chosen COMTAIL reference pairs. The sample excludes exact normalized source matches to IndicQE-APE and reuses the reference workload of the earlier NLLB benchmark. Both checkpoints were pinned. Marian's publisher declares Apache 2.0; NLLB and COMTAIL are restricted to this research comparison. chrF++ is independent of the policy's QE features but is an automated reference metric. [Marian](https://huggingface.co/Helsinki-NLP/opus-mt-en-hi) · [NLLB](https://huggingface.co/facebook/nllb-200-distilled-600M) · [COMTAIL](https://huggingface.co/datasets/HimangY/COMTAIL)

| Policy | Mean segment chrF++ | Coverage | NLLB fraction | p95 generation |
|---|---:|---:|---:|---:|
| Always Marian | 35.99 | 100% | 0% | 683 ms |
| Always NLLB | 59.77 | 100% | 100% | 1,395 ms |
| Random at QE escalation rate | 46.05 | 100% | 42.2% | 1,686 ms |
| Classical QE escalation | 49.20 | 100% | 42.2% | 2,022 ms |
| Fixed surcharge | 43.00 | 100% | 21.9% | 1,783 ms |
| Recheck and abstain | 48.71 | 89.1% | 42.2% | 2,022 ms |
| Reference oracle | 60.54 | unavailable | unavailable | unavailable |

The escalating policy exceeded the matched random-policy mean by 3.15 points in this experiment and trailed always-NLLB. It used more generated tokens per source than either fixed model and had a worse p95 than always-NLLB. Rechecking reduced coverage and increased the fraction below the chrF++ proxy boundary among accepted candidates from 40.6% to 42.1%. Aggregate latency sums independent warmed generation times for both sequential calls, excluding QE, queueing and network time. The fixed surcharge raises the threshold by 0.05 as a scenario penalty and carries no monetary interpretation. No independent human rating, provider invoice, or latency guarantee is inferred. [Matched replay](results/sarr-routing.json)
