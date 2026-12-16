# Dataset report

IndicQE-APE revision `8ceab5326565ec674ab7b2262e1dee0aeed46804` supplied 6,354 eligible train, 325 validation and 1,019 publisher test English–Hindi candidates. The adapter selects WMT-linked finite human segment DA z-means and retains publisher domain, source lineage, annotator count and disagreement flag. The English–Hindi pair is CC BY 4.0 per the publisher. [Pinned release](https://huggingface.co/datasets/surrey-nlp/IndicQE-APE/tree/8ceab5326565ec674ab7b2262e1dee0aeed46804/data/pairs/en-hi) · [Dataset paper](https://aclanthology.org/2026.wmt-main.19/)

| Partition | Rows | Source groups |
|---|---:|---:|
| Train | 4,675 | 4,671 |
| Validation | 1,001 | 1,001 |
| Calibration | 1,002 | 1,001 |
| Held-out publisher test | 1,019 | 1,019 |

One development row overlapped a test group and was removed. No rows were rejected by canonical parsing. The prepared split joins normalized source matches, available document links and near matches detected by single-token deletion signatures on 8–96-token sources. This catches some lexical variants. Paraphrases, document links missing from the supplied files, and reliably identifying the generating provider remain unresolved. WMT23 and WMT24 are upstream benchmark sources and require a separate overlap audit before use as independent validation. [WMT23](https://aclanthology.org/2023.wmt-1.52/) · [WMT24](https://aclanthology.org/2024.wmt-1.3/)

COMTAIL and FLORES+ supply reference translations for generation evaluation. Human DA and MQM annotate candidate quality. COMTAIL declares CC BY-NC-SA 4.0 and is scoped to the separate research-only benchmark. [COMTAIL](https://huggingface.co/datasets/HimangY/COMTAIL) · [FLORES+](https://huggingface.co/datasets/openlanguagedata/flores_plus)
