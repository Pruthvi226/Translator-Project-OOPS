# Reproducibility report

The release archive SHA-256 is `b8b0b76783024b85797e5cc75064eb83fc5288b41e9654dabc7be6ae944011f6`. Place the official archive at `research-data/flores200.tar.gz`. Install a compatible PyTorch wheel for the chosen accelerator and install the recorded local benchmark versions with `pip install -r research/requirements-flores.txt`. The Windows GPU run uses PyTorch 2.10.0+cu128. [FLORES-200 download and format](https://github.com/facebookresearch/flores/tree/main/flores200)

Download the relevant files from the pinned model pages below. Use the original weights and tokenizer files from each revision. Place `config.json`, `tokenizer_config.json`, `tokenizer.json`, `sentencepiece.bpe.model` and `pytorch_model.bin` in `research-data/models/nllb`. Place `config.json`, `tokenizer_config.json`, `source.spm`, `target.spm`, `vocab.json` and `pytorch_model.bin` in `research-data/models/marian-hi`. The runner is offline and records the actual file hashes. [Pinned NLLB](https://huggingface.co/facebook/nllb-200-distilled-600M/tree/f8d333a098d19b4fd9a8b18f94170487ad3f821d) · [Pinned Marian](https://huggingface.co/Helsinki-NLP/opus-mt-en-hi/tree/75d7f7c9232b2891c7d65fe4ef635616c72be867)

```sh
python -m research.run_all --config research/configs/flores-cpu-smoke.json --out research-runs/flores-smoke
python -m research.run_all --config research/configs/flores-gpu.json --out research-runs/flores-gpu --fetch
```

Use the same checkout, model files, configuration and output path to resume. Completed generation batches are written atomically and skipped on restart. Each direction records a manifest, measured runtime sessions, predictions and a report. The routing workflow fits and records a checkpoint and freeze before the paired holdout is evaluated. Load the joblib output only from a trusted local run.

The fetch option downloads the official release and the model snapshots used in the selected profile. Use `python -m research.fetch_flores --verify-only` to verify an existing cache. The local run used Python 3.13.7, batch size 64, greedy decoding and FP16. The preliminary batch-16 timing pilot is reported separately. Its paired comparison uses only the complete matched prefix. [Pinned Marian English–German](https://huggingface.co/Helsinki-NLP/opus-mt-en-de/tree/6183067f769a302e3861815543b9f312c71b0ca4)

```sh
python -m research.flores_domain_transfer research-runs/flores-gpu research-runs/domain-transfer.json
python -m research.flores_language_transfer research-runs/flores-gpu research-runs/language-transfer.json
python -m research.adapt_marian fit --out research-runs/marian-lora
python -m research.adapt_marian evaluate --out research-runs/marian-lora --batch-size 64
python -m research.measure_cascade --frozen research-runs/flores-gpu/routing --out research-runs/flores-live
```

The article hash groups related sentences for the routing split and bootstrap. The benchmark saves corpus BLEU, chrF and chrF++ on both the full cohort and successful outputs. Batch timing covers tokenization, generation and decoding. Timing for a batch of 16 describes one request to the benchmark loop. Production request latency, routing overhead and monetary cost require independent measurement.

[Historical IndicQE and COMTAIL reproduction](REPRODUCIBILITY.md)

The Windows classical recheck uses the pinned public IndicQE release and the preparation commands in the historical guide. Restore both locally generated classical JSON exports in a fresh process and check their test predictions with:

```sh
python -m research.recheck_indicqe research-data/indicqe-prepared research-runs/rebuilt-classical research-runs/recheck-indicqe
```

The aggregate report records the exact local dependencies, checkpoint hashes and prediction hash. It reproduces the sparse model selection and nearly reproduces the historical sparse AP. The four Windows partition files each match their historical SHA-256 when CRLF is normalized to LF. The new manifest binds their original local bytes. The checkpoints are fresh fits with their own digests. [Historical manifest](results/indicqe-manifest.json) · [Recheck evidence](results/indicqe-windows-recheck.json)

The shared GPU benchmark and LoRA runs started at `73cd86d88f60b18e0dc1caba4b4528430b96b9ab`. The German Marian extension, language transfer, and live timing ran from the same checkout with the extension sources present before their publication commit. Their Git blob IDs are `ff64303faadd8419675a723d5b89e7870a907157` for the generation runner, `bf75d533218c7c0d6eabe5034706b2eade94a372` for language transfer and `ffb65b85b822023e7bd81f8fb16b6974622292bd` for live timing.
