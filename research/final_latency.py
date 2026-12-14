"""Time actual source-only, sequential, standalone, and quantized inference."""
import argparse
import json
import random
import time
from pathlib import Path

import numpy as np
import psutil
import torch
from sacrebleu.metrics import CHRF

from research.final_benefit import score, vector
from research.final_inference import Engine
from research.multilingual import read_split, sample
from research.qe.data import digest, write_json


def timed(args):
    metric = CHRF(word_order=2)
    args.out.mkdir(parents=True, exist_ok=True)
    if args.quantized:
        rows = sample(read_split(args.flores, "en-hi", "dev"), args.limit)
        engines = {"heavy": Engine("nllb", "en-hi", args.models, args.device),
                   "int8": Engine("nllb", "en-hi", args.models, args.device, args.quantized)}
        policies = ("heavy", "int8")
        manifest_sha = digest(args.flores)
    else:
        path = args.dataset / "en-hi.json"
        rows = sample(json.loads(path.read_bytes()), args.limit)
        manifest_sha = digest(path)
        policy = json.loads(args.policy.read_bytes())["models"]
        engines = {"heavy": Engine("nllb", "en-hi", args.models, args.device),
                   "light": Engine("marian-hi", "en-hi", args.models, args.device)}
        policies = ("heavy", "pre", "sequential")
    rng = random.Random(17)
    process = psutil.Process()
    if args.device == "cuda":
        torch.cuda.reset_peak_memory_stats()
    for instance in engines.values():
        instance.translate(["A short warm-up sentence."])
    results = []
    for row in rows:
        for policy_name in rng.sample(policies, k=len(policies)):
            source = row["source"]
            calls = []

            def invoke(name):
                calls.append(name)
                return engines[name].translate([source])[0]

            started = time.perf_counter()
            if policy_name in engines:
                result = invoke(policy_name)
            else:
                predictor = policy[policy_name]
                result = invoke("light") if policy_name == "sequential" else None
                value = score(predictor, vector("en-hi", source, result)).mean()
                threshold = predictor["pairs"]["en-hi"]["variants"]["0"]["threshold"]
                if value >= threshold:
                    result = invoke("heavy")
                elif result is None:
                    result = invoke("light")
            elapsed = (time.perf_counter() - started) * 1000
            results.append({"id": row["id"], "group": row["group"], "policy": policy_name, "ms": elapsed,
                            "calls": calls, "failed": not result,
                            "chrf_pp": metric.sentence_score(result, [row["reference"]]).score if result else 0.})
    raw_path = args.out / "per-request.json"
    write_json(raw_path, results)
    summary = {}
    baseline = {r["id"]: r for r in results if r["policy"] == "heavy"}
    for name in policies:
        records = [r for r in results if r["policy"] == name]
        times = [r["ms"] for r in records]
        summary[name] = {"requests": len(records), "mean_ms": float(np.mean(times)),
                         "p50_p90_p95_p99_ms": np.percentile(times, [50, 90, 95, 99]).tolist(),
                         "serial_throughput_hz": 1000 / float(np.mean(times)),
                         "mean_chrf_pp": float(np.mean([r["chrf_pp"] for r in records])),
                         "model_calls": sum(len(r["calls"]) for r in records),
                         "heavy_calls": sum("heavy" in r["calls"] or "int8" in r["calls"] for r in records),
                         "empty_results": sum(r["failed"] for r in records),
                         "paired_mean_time_delta_ms": float(np.mean([r["ms"] - baseline[r["id"]]["ms"] for r in records]))}
    mem = process.memory_info()
    write_json(args.out / "report.json", {"scope": "warm local single-request serial, randomized interleaving",
                                         "dataset_sha256": manifest_sha, "measurements_sha256": digest(raw_path),
                                         "gpu": torch.cuda.get_device_name() if args.device == "cuda" else None,
                                         "cpu_rss_bytes_after_run": mem.rss,
                                         "torch_peak_allocated_bytes": torch.cuda.max_memory_allocated()
                                         if args.device == "cuda" else None,
                                         "torch_allocator_excludes_optimized_engine": args.quantized is not None,
                                         "load_ms": {key: engine.load_ms for key, engine in engines.items()},
                                         "policies": summary})
    print(json.dumps(summary), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=Path("research-data/final-wmt24"))
    parser.add_argument("--flores", type=Path, default=Path("research-data/flores200.tar.gz"))
    parser.add_argument("--models", type=Path, default=Path("research-data/models"))
    parser.add_argument("--policy", type=Path, default=Path("research-runs/final/benefit.json"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--device", choices=("cuda", "cpu"), default="cuda")
    parser.add_argument("--limit", type=int, default=96)
    parser.add_argument("--quantized", type=Path)
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("Request count must be positive")
    timed(args)


if __name__ == "__main__":
    main()
