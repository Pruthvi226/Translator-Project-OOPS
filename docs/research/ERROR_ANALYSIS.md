# Error analysis and human review

## FLORES English–Hindi

| Source slice | n | Marian mean segment chrF++ | NLLB mean segment chrF++ | Marian / NLLB numeric mismatches |
| --- | ---: | ---: | ---: | ---: |
| Full cohort | 1,012 | 31.35 | 52.17 | 73 / 21 |
| Contains digits | 196 | 30.83 | 53.51 | 67 / 16 |
| More than 30 whitespace-separated words | 116 | 31.04 | 55.05 | 19 / 4 |

Both systems returned nonempty outputs on all inputs. Numeric mismatch compares Unicode decimal-digit multisets. It can flag equivalent text where numbers are spelled out or reformatted and can miss wrong units or swapped associations. The long-input slice combines length, topic and sentence construction. These exploratory indicators motivate bilingual review, with separate outcomes for model adequacy and gains from escalation. [Raw-prediction-linked analysis](results/flores-error-analysis.json)

## Human review protocol

Treat mismatch of numerals, script changes, length and repetition as observable proxies. A bilingual review should additionally label entity substitutions, dates, negation, unsupported additions, omissions, informal and code-mixed usage, and regional variants. Preserve document context where available and report denominators for each slice. Dataset domain labels may be inferred and small slices are exploratory.

For provider validation, give each bilingual annotator a randomized packet containing a neutral item identifier, source, candidate and permitted context. Hide provider, model score and the other reviewer's annotation. Ask reviewers to mark error spans, category, severity and whether the candidate is acceptable for the stated use. Double-rate each candidate independently, retain raw judgments, and send disagreements to a third bilingual adjudicator. Report raw and chance-adjusted agreement with denominators. Automated proxy flags can prioritize inspection and remain visibly identified as automated. Independent bilingual review has yet to be performed.

## Observed diagnostic slices

| Slice | Candidates | Low-DA fraction | Classical AP | XLM-R AP |
|---|---:|---:|---:|---:|
| General | 393 | 0.555 | 0.738 | 0.609 |
| Education | 335 | 0.597 | 0.763 | 0.619 |
| Tourism | 276 | 0.496 | 0.727 | 0.645 |
| Long source, 25+ whitespace tokens | 363 | 0.556 | 0.786 | 0.601 |
| Latin and Devanagari in candidate | 211 | 0.706 | 0.897 | 0.695 |
| Digit sequence mismatch | 21 | 0.857 | 0.957 | 0.841 |

These post-hoc overlapping slices do not isolate causal error types. Mixed script can be legitimate. The digit proxy can flag equivalent formatting or miss spelled-out numbers. The aggregate script withholds AP and Brier for slices below 20 rows or containing only one class. Provider and reverse-direction comparisons remain unavailable. [Machine-readable slices](results/slices.json)

## SARR diagnosis

Candidate-only character AP was 0.272, length-only AP was 0.239, and the paired text-only model reached 0.282 on validation. The scores expose plausible lexical or length shortcuts without establishing a causal provider artifact. No provider ID was populated in the development partitions, and SARR did not infer missing providers from text. [Controls](DISTRIBUTION_SHIFT_ANALYSIS.md)
