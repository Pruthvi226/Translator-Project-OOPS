"""Small, reproducible NLLB benchmark on held-out COMTAIL references."""
import argparse
import csv
import hashlib
import json
import time
from pathlib import Path

from .data import canonical, digest, write_json

MODEL = "facebook/nllb-200-distilled-600M"
REVISION = "f8d333a098d19b4fd9a8b18f94170487ad3f821d"
DATA_REVISION = "aca797fd5fdd2b3d4443dfd832abfda85404cf63"


def reference_sample(path, excluded, n):
    pairs = {}
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            key = canonical(row["src"])
            if (row["srclng"], row["tgtlng"]) != ("eng", "hin") or not key or key in excluded:
                continue
            if row["ref"].strip():
                pairs.setdefault(key, set()).add((row["src"], row["ref"]))
    ranked = sorted(pairs, key=lambda key: hashlib.sha256(key.encode()).digest())
    return [next(iter(pairs[key])) for key in ranked if len(pairs[key]) == 1][:n]


def benchmark(corpus, prepared, output, n):
    import numpy as np
    import torch
    from sacrebleu.metrics import CHRF
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    from evaluation.run import score

    if n < 1:
        raise ValueError("Provide a positive sample size")
    excluded = {canonical(row["source"]) for split in ("train", "validation", "calibration", "test")
                for row in json.loads((prepared / f"{split}.json").read_bytes())}
    sample = reference_sample(corpus, excluded, n)
    if len(sample) != n:
        raise ValueError("Insufficient independent English–Hindi reference pairs")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION, src_lang="eng_Latn")
    model = AutoModelForSeq2SeqLM.from_pretrained(MODEL, revision=REVISION, weights_only=True,
                                                 dtype=torch.float16 if device == "cuda" else torch.float32)
    model.to(device).eval()
    target = tokenizer.convert_tokens_to_ids("hin_Deva")

    def translate(source):
        tokens = tokenizer(source, return_tensors="pt", truncation=True, max_length=256).to(device)
        with torch.inference_mode():
            generated = model.generate(**tokens, forced_bos_token_id=target, max_new_tokens=128, num_beams=1)
        return tokenizer.decode(generated[0], skip_special_tokens=True)

    translate(sample[0][0])
    if device == "cuda":
        torch.cuda.reset_peak_memory_stats()
    records = []
    started = time.perf_counter()
    for source, reference in sample:
        start = time.perf_counter()
        hypothesis = translate(source)
        records.append({"provider": MODEL, "src_lang": "en", "target_lang": "hi",
                        "source": source, "reference": reference, "hypothesis": hypothesis,
                        "latency_ms": (time.perf_counter() - start) * 1000})
    report = score(records, elapsed=time.perf_counter() - started)[0]
    chrf = CHRF(word_order=2)
    chrf_pp = chrf.corpus_score([r["hypothesis"] for r in records], [[r["reference"] for r in records]]).score
    write_json(output, {"model": MODEL, "model_revision": REVISION, "dataset": "HimangY/COMTAIL",
                        "dataset_revision": DATA_REVISION, "source_sha256": digest(corpus),
                        "n": n, "device": device, "parameters": sum(p.numel() for p in model.parameters()),
                        "bleu": report["bleu"], "bleu_signature": report["bleu_signature"],
                        "chrf_pp": chrf_pp, "chrf_pp_signature": str(chrf.get_signature()),
                        "p50_ms": report["p50_ms"], "p95_ms": report["p95_ms"],
                        "p99_ms": float(np.percentile([r["latency_ms"] for r in records], 99)),
                        "throughput_per_s": report["requests_per_second"],
                        "peak_cuda_bytes": torch.cuda.max_memory_allocated() if device == "cuda" else None,
                        "paid_provider_cost_usd": None})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("corpus", "prepared", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--n", type=int, default=64)
    benchmark(**vars(parser.parse_args()))
