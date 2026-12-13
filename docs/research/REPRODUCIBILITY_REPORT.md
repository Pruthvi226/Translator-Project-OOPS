# Reproducibility report

The release archive SHA-256 is `b8b0b76783024b85797e5cc75064eb83fc5288b41e9654dabc7be6ae944011f6`. Place the official archive at `research-data/flores200.tar.gz`. Use a compatible CUDA PyTorch wheel for the GPU run and install the metrics, scientific and application test dependencies from `requirements-dev.txt`. The benchmark also uses Transformers 4.57.6, SentencePiece 0.2.1, psutil 7.2.2 and sacremoses 0.2.0. [FLORES-200 download and format](https://github.com/facebookresearch/flores/tree/main/flores200)

Download the relevant files from the pinned model pages below. Use the original weights and tokenizer files from each revision. Place `config.json`, `tokenizer_config.json`, `tokenizer.json`, `sentencepiece.bpe.model` and `pytorch_model.bin` in `research-data/models/nllb`. Place `config.json`, `tokenizer_config.json`, `source.spm`, `target.spm`, `vocab.json` and `pytorch_model.bin` in `research-data/models/marian-hi`. The runner is offline and records the actual file hashes. [Pinned NLLB](https://huggingface.co/facebook/nllb-200-distilled-600M/tree/f8d333a098d19b4fd9a8b18f94170487ad3f821d) · [Pinned Marian](https://huggingface.co/Helsinki-NLP/opus-mt-en-hi/tree/75d7f7c9232b2891c7d65fe4ef635616c72be867)

```sh
python -m research.run_all --config research/configs/flores-cpu-smoke.json --out research-runs/flores-smoke
python -m research.run_all --config research/configs/flores-gpu.json --out research-runs/flores-gpu
```

Use the same checkout, model files, configuration and output path to resume. Completed generation batches are written atomically and skipped on restart. Each direction records a manifest, measured runtime sessions, predictions and a report. The routing workflow fits and records a checkpoint and freeze before the paired holdout is evaluated. Load the joblib output only from a trusted local run.

The article hash groups related sentences for the routing split and bootstrap. The benchmark saves corpus BLEU, chrF and chrF++ on both the full cohort and successful outputs. Batch timing covers tokenization, generation and decoding. Timing for a batch of 16 describes one request to the benchmark loop. Production request latency, routing overhead and monetary cost require independent measurement.

[Historical IndicQE and COMTAIL reproduction](REPRODUCIBILITY.md)
