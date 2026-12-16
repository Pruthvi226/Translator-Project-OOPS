# Model and routing card

| Model | Input and output | Validated use and limitations |
| --- | --- | --- |
| Marian / OPUS-MT | English source to a Hindi candidate. | Pinned Apache-2.0 checkpoint. The existing CPU provider is independently opt-in and restricted to explicit English–Hindi. [Model](https://huggingface.co/Helsinki-NLP/opus-mt-en-hi) |
| Marian English–German | English source to a German candidate. | Pinned CC BY 4.0 research benchmark checkpoint. [Model](https://huggingface.co/Helsinki-NLP/opus-mt-en-de) |
| Marian English–Hindi LoRA | Frozen Marian plus rank-eight query and value projection updates. | Local pilot trained on FLORES development sentences. The held-out improvement is small and based on one seed. |
| NLLB distilled 600M | One source and explicit target language to a translation. | CC BY-NC 4.0 research checkpoint. The model card recommends sentence-level research use. [Model](https://huggingface.co/facebook/nllb-200-distilled-600M) |
| Historical char TF–IDF logistic and XLM-R | English source and Hindi hypothesis to a probability for DA z-score below −0.5. | Tested on the historical IndicQE-APE cohort. Classifier quality and calibration vary with provider and prevalence. [Model comparison](MODEL_COMPARISON.md) |
| FLORES-200 cascade | Source and Marian hypothesis to a score for whether NLLB will gain at least five segment chrF++ points. | Local offline experiment. The probability is for an automatic reference-overlap event. It requires a separate bilingual study to characterize human adequacy. |

Existing live translation routes remain scoped to their own provider settings and artifact checks. Experimental models and prediction checkpoints are kept in local research storage. [Serving and checkpoint conventions](../../research/README.md)
