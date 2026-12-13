# Dataset cards

| Release | Scope and lineage | Restrictions and limitations |
| --- | --- | --- |
| FLORES-200 official archive | Parallel sentences aligned by publisher index. `dev` has 997 sentences and `devtest` has 1,012. Aligned article metadata covers WikiNews, WikiBooks and WikiVoyage. The benchmark includes English, Hindi, Telugu, Tamil, Bengali, German, French and Spanish. [Publisher](https://github.com/facebookresearch/flores/tree/main/flores200) | The official project publishes under CC BY-SA 4.0. FLORES is a published NLLB benchmark. Article alignment and exact source overlap controls are implemented for routing. |
| IndicQE-APE English–Hindi | Pinned release `8ceab5326565ec674ab7b2262e1dee0aeed46804`. Prepared counts are 4,675 training, 1,001 validation, 1,002 calibration and 1,019 test. Labels are publisher-standardized WMT direct assessment. [Dataset](https://huggingface.co/datasets/surrey-nlp/IndicQE-APE/tree/8ceab5326565ec674ab7b2262e1dee0aeed46804) | English–Hindi permission is recorded in the prepared manifest. Keep sense of score normalization and panel provenance. Held-out prevalence differs materially from training and validation. |
| COMTAIL | Pinned English–Hindi article references at `aca797fd5fdd2b3d4443dfd832abfda85404cf63`. The prior branch sampled 64 sources with exact exclusions against IndicQE. [Dataset](https://huggingface.co/datasets/HimangY/COMTAIL) | CC BY-NC-SA 4.0. Prior provider results use one small exploratory proxy cohort. |

The [historical dataset report](DATASET_REPORT.md) documents group construction, evidence declarations, artifact hashes and annotation lineage. All four rebuilt IndicQE partitions match the historical SHA-256 after newline normalization. [Local FLORES reproduction](REPRODUCIBILITY_REPORT.md)
