"""Measure real sequential calls for a frozen local cascade."""
import argparse
import json
import random
import time
from pathlib import Path

import joblib
import numpy as np
import torch
from sacrebleu.metrics import CHRF
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

from backend.app.services.quality_features import features
from research.flores_routing import calibrate, probabilities
from research.multilingual import ARCHIVE_SHA256, read_split, sample
from research.qe.data import canonical, digest, write_json


def run(archive, models, frozen, out, limit):
    if digest(archive) != ARCHIVE_SHA256:
        raise ValueError("FLORES-200 archive SHA-256 mismatch")
    freeze = frozen / "freeze.json"
    artifact = frozen / "routing.joblib"
    manifest = json.loads(freeze.read_bytes())
    if digest(artifact) != manifest["artifact_sha256"]:
        raise ValueError("Router checksum mismatch")
    bundle = joblib.load(artifact)
    development = read_split(archive, "en-hi", "dev")
    dev_groups = {row["group"] for row in development}
    dev_sources = {canonical(row["source"]) for row in development}
    eligible = [row for row in read_split(archive, "en-hi", "devtest")
                if row["group"] not in dev_groups and canonical(row["source"]) not in dev_sources]
    rows = sample(eligible, limit)
    providers = {}
    for alias in ("marian-hi", "nllb"):
        expected = json.loads((frozen.parent / alias / "dev" / "en-hi" / "manifest.json").read_bytes())
        directory = models / alias
        if expected["model_files_sha256"] != {p.name: digest(p) for p in sorted(directory.iterdir()) if p.is_file()}:
            raise ValueError(f"Model cache differs from development for {alias}")
        tokenizer = AutoTokenizer.from_pretrained(directory, local_files_only=True)
        model = AutoModelForSeq2SeqLM.from_pretrained(directory, local_files_only=True, weights_only=True,
                                                     dtype=torch.float16).to("cuda").eval()
        options = {}
        if alias == "nllb":
            tokenizer.src_lang = "eng_Latn"
            options["forced_bos_token_id"] = tokenizer.convert_tokens_to_ids("hin_Deva")
        providers[alias] = (tokenizer, model, options)

    def translate(alias, source):
        tokenizer, model, options = providers[alias]
        tokens = tokenizer(source, return_tensors="pt", truncation=True, max_length=256).to("cuda")
        with torch.inference_mode():
            outputs = model.generate(**tokens, max_new_tokens=128, num_beams=1, **options)
        return tokenizer.decode(outputs[0], skip_special_tokens=True).strip()

    for alias in providers:
        translate(alias, "Hello.")
    torch.cuda.reset_peak_memory_stats()
    policies = ("always_marian", "always_nllb", "cascade")
    metric = CHRF(word_order=2)
    rng = random.Random(17)
    predictions = []
    # Rotate policy execution within each source to spread time-order effects.
    for row in rows:
        ordered = rng.sample(policies, k=len(policies))
        for policy in ordered:
            started = time.perf_counter()
            source = row["source"]
            if policy == "always_nllb":
                prediction = translate("nllb", source)
                called = ["nllb"]
            else:
                prediction = translate("marian-hi", source)
                called = ["marian-hi"]
                if policy == "cascade":
                    vector = np.asarray([features(source, prediction)])[:, bundle["columns"]]
                    ensemble = probabilities(bundle["models"], vector)
                    score = calibrate(bundle, ensemble.mean(axis=0))[0] + bundle["gamma"] * ensemble.std()
                    if score >= bundle["cutoff"]:
                        prediction = translate("nllb", source)
                        called.append("nllb")
            elapsed = (time.perf_counter() - started) * 1000
            quality = metric.sentence_score(prediction, [row["reference"]]).score if prediction else 0.0
            predictions.append({"id": row["id"], "policy": policy, "output": prediction, "chrf_pp": quality,
                                "ms": elapsed, "calls": called})
    out.mkdir(parents=True, exist_ok=True)
    path = out / "predictions.json"
    write_json(path, predictions)
    report = {}
    for policy in policies:
        subset = [row for row in predictions if row["policy"] == policy]
        report[policy] = {"p50_p95_ms": np.percentile([row["ms"] for row in subset], [50, 95]).tolist(),
                          "mean_chrf_pp": float(np.mean([row["chrf_pp"] for row in subset])),
                          "model_calls_per_input": float(np.mean([len(row["calls"]) for row in subset])),
                          "nllb_fraction": float(np.mean(["nllb" in row["calls"] for row in subset])),
                          "failures": sum(not row["output"] for row in subset)}
    write_json(out / "report.json", {"rows": len(rows), "gpu": torch.cuda.get_device_name(),
                                     "peak_cuda_bytes": torch.cuda.max_memory_allocated(), "scope": "warm local CUDA",
                                     "freeze_sha256": digest(freeze), "dataset_sha256": ARCHIVE_SHA256,
                                     "predictions_sha256": digest(path), "policies": report})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=Path("research-data/flores200.tar.gz"))
    parser.add_argument("--models", type=Path, default=Path("research-data/models"))
    parser.add_argument("--frozen", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--limit", type=int, default=32)
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("Limit must be positive")
    run(**vars(args))


if __name__ == "__main__":
    main()
