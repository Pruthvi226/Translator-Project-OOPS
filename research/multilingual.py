"""Pinned FLORES-200 inference with resumable batch artifacts and strict model attribution."""
import argparse
import csv
import hashlib
import json
import math
import platform
import subprocess
import tarfile
import time
import unicodedata
from importlib.metadata import version
from pathlib import Path

from research.qe.data import canonical, digest, write_json
from research.qe.generation import MODEL, REVISION

ARCHIVE_SHA256 = "b8b0b76783024b85797e5cc75064eb83fc5288b41e9654dabc7be6ae944011f6"
MODELS = {
    "nllb": (MODEL, REVISION),
    "marian-hi": ("Helsinki-NLP/opus-mt-en-hi", "75d7f7c9232b2891c7d65fe4ef635616c72be867"),
    "marian-de": ("Helsinki-NLP/opus-mt-en-de", "6183067f769a302e3861815543b9f312c71b0ca4"),
}
MARIAN_DIRECTIONS = {"marian-hi": "en-hi", "marian-de": "en-de"}
CODES = {"en": "eng_Latn", "hi": "hin_Deva", "te": "tel_Telu", "ta": "tam_Taml",
         "bn": "ben_Beng", "de": "deu_Latn", "fr": "fra_Latn", "es": "spa_Latn"}
DIRECTIONS = ("en-hi", "hi-en", "en-te", "te-en", "en-ta", "en-bn", "en-de", "en-fr", "en-es")


def read_split(archive, direction, split):
    src, tgt = direction.split("-")
    root = "./flores200_dataset"
    with tarfile.open(archive, "r:gz") as corpus:
        def read(member):
            with corpus.extractfile(f"{root}/{member}") as stream:
                return stream.read().decode("utf-8").splitlines()

        source = read(f"{split}/{CODES[src]}.{split}")
        reference = read(f"{split}/{CODES[tgt]}.{split}")
        metadata = csv.DictReader(read(f"metadata_{split}.tsv"), delimiter="\t")
        rows = []
        for index, (text, ref, meta) in enumerate(zip(source, reference, metadata, strict=True)):
            text, ref = (unicodedata.normalize("NFC", item.strip()) for item in (text, ref))
            if not text or not ref or not meta["URL"]:
                raise ValueError(f"Missing aligned text or metadata at {split}:{index + 1}")
            rows.append({"id": index + 1, "source": text, "reference": ref,
                         "group": hashlib.sha256(meta["URL"].encode()).hexdigest(),
                         "domain": meta["domain"]})
    return rows


def sample(rows, limit):
    if limit is None:
        return rows
    ordered = sorted(rows, key=lambda row: hashlib.sha256(canonical(row["source"]).encode()).digest())
    return sorted(ordered[:limit], key=lambda row: row["id"])


def summarize(rows):
    import numpy as np
    from sacrebleu.metrics import BLEU, CHRF

    valid = [row for row in rows if row["hypothesis"]]
    times = [row["batch_ms"] for row in rows if row["batch_offset"] == 0]
    metrics = {"bleu": BLEU(), "chrf": CHRF(), "chrf_pp": CHRF(word_order=2)}
    report = {}
    for scope, subset in (("all", rows), ("successful", valid)):
        report[scope] = {}
        for name, metric in metrics.items():
            result = metric.corpus_score([r["hypothesis"] for r in subset], [[r["reference"] for r in subset]]) if subset else None
            report[scope][name] = result.score if result else None
            report[scope][name + "_signature"] = str(metric.get_signature()) if result else None
    return {**report, "examples": len(rows), "failures": len(rows) - len(valid),
            "failure_rate": (len(rows) - len(valid)) / len(rows), "batches": len(times),
            "mean_batch_ms": float(np.mean(times)), "p50_batch_ms": float(np.median(times)),
            "p95_batch_ms": float(np.percentile(times, 95)),
            "warm_examples_per_second": len(rows) / (sum(times) / 1000)}


def run(args):
    import psutil
    import torch
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    source_hash = digest(args.archive)
    if source_hash != ARCHIVE_SHA256:
        raise ValueError("FLORES-200 archive SHA-256 mismatch")
    marian_direction = MARIAN_DIRECTIONS.get(args.model)
    if marian_direction is not None and args.directions != [marian_direction]:
        raise ValueError(f"The pinned Marian checkpoint supports {marian_direction} only")
    model_id, revision = MODELS[args.model]
    model_path = args.models_dir / args.model
    files = {path.name: digest(path) for path in sorted(model_path.iterdir()) if path.is_file()}
    device = args.device
    dtype = torch.float16 if device == "cuda" else torch.float32
    process = psutil.Process()
    tokenizer = None
    model = None
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    for direction in args.directions:
        rows = sample(read_split(args.archive, direction, args.split), args.limit)
        directory = args.out / args.model / args.split / direction
        directory.mkdir(parents=True, exist_ok=True)
        manifest = directory / "manifest.json"
        metadata = {"experiment_id": f"flores200/{args.model}/{args.split}/{direction}",
                    "dataset": "facebookresearch/flores/flores200", "dataset_sha256": source_hash,
                    "model": model_id, "revision": revision, "model_files_sha256": files,
                    "split": args.split, "direction": direction, "ids": [r["id"] for r in rows],
                    "commit": commit, "device": device, "dtype": str(dtype),
                    "platform": platform.platform(), "logical_processors": psutil.cpu_count(),
                    "ram_bytes": psutil.virtual_memory().total,
                    "gpu": torch.cuda.get_device_name() if device == "cuda" else None,
                    "packages": {package: version(package) for package in
                                 ("torch", "transformers", "sacrebleu", "numpy", "psutil")},
                    "seed": 17, "batch_size": args.batch_size, "num_beams": args.beams,
                    "input_token_limit": 256, "new_token_limit": 128}
        if manifest.exists():
            if json.loads(manifest.read_bytes()) != metadata:
                raise ValueError(f"Resume configuration differs for {directory}")
        else:
            write_json(manifest, metadata)
        batch_count = math.ceil(len(rows) / args.batch_size)
        completed = [directory / f"batch-{index:05d}.json" for index in range(batch_count)]
        load_ms = None
        if not all(path.exists() for path in completed):
            torch.manual_seed(17)
            if device == "cuda":
                torch.cuda.reset_peak_memory_stats()
            if tokenizer is None:
                start = time.perf_counter()
                tokenizer = AutoTokenizer.from_pretrained(model_path, local_files_only=True)
                model = AutoModelForSeq2SeqLM.from_pretrained(model_path, local_files_only=True,
                                                             weights_only=True, dtype=dtype).to(device).eval()
                if device == "cuda":
                    torch.cuda.synchronize()
                load_ms = (time.perf_counter() - start) * 1000
            src, tgt = direction.split("-")
            generation = {"num_beams": args.beams, "max_new_tokens": 128}
            if args.model == "nllb":
                tokenizer.src_lang = CODES[src]
                generation["forced_bos_token_id"] = tokenizer.convert_tokens_to_ids(CODES[tgt])

            def translate(texts):
                start = time.perf_counter()
                tokens = tokenizer(texts, return_tensors="pt", padding=True, truncation=True,
                                   max_length=256).to(device)
                with torch.inference_mode():
                    output = model.generate(**tokens, **generation)
                decoded = tokenizer.batch_decode(output, skip_special_tokens=True)
                return decoded, (time.perf_counter() - start) * 1000

            # This uses a constant independent of the evaluation rows.
            _, first_ms = translate([{"en": "Hello.", "hi": "नमस्ते।", "te": "నమస్కారం."}[src]])
            runtime_path = directory / "runtime.json"
            runtime = json.loads(runtime_path.read_bytes()) if runtime_path.exists() else {
                "parameters": sum(p.numel() for p in model.parameters()), "sessions": [],
            }
            runtime["sessions"].append({
                "model_load_ms": load_ms, "first_request_ms": first_ms,
                "cpu_rss_sampled_bytes": process.memory_info().rss,
                "peak_cuda_allocated_bytes": torch.cuda.max_memory_allocated() if device == "cuda" else None,
            })
            session = runtime["sessions"][-1]
            runtime_path.with_suffix(".json.partial").unlink(missing_ok=True)
            write_json(runtime_path, runtime)
            for index, path in enumerate(completed):
                if path.exists():
                    continue
                batch = rows[index * args.batch_size:(index + 1) * args.batch_size]
                hypotheses, elapsed = translate([row["source"] for row in batch])
                records = [{**row, "hypothesis": hypothesis.strip(), "batch_ms": elapsed,
                            "batch_offset": offset} for offset, (row, hypothesis) in
                           enumerate(zip(batch, hypotheses, strict=True))]
                session["cpu_rss_sampled_bytes"] = max(session["cpu_rss_sampled_bytes"], process.memory_info().rss)
                if device == "cuda":
                    session["peak_cuda_allocated_bytes"] = torch.cuda.max_memory_allocated()
                write_json(runtime_path, runtime)
                path.with_suffix(".json.partial").unlink(missing_ok=True)
                write_json(path, records)
        predictions = [row for path in completed for row in json.loads(path.read_bytes())]
        if [row["id"] for row in predictions] != metadata["ids"]:
            raise ValueError(f"Unexpected prediction IDs in {directory}")
        with (directory / "predictions.jsonl").open("w", encoding="utf-8") as stream:
            for row in predictions:
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        report = summarize(predictions)
        report.update(predictions_sha256=digest(directory / "predictions.jsonl"),
                      documents=len({r["group"] for r in predictions}),
                      duplicate_sources=len(predictions) - len({canonical(r["source"]) for r in predictions}))
        write_json(directory / "report.json", report)
        print(metadata["experiment_id"], report["examples"], report["all"]["chrf_pp"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=Path("research-data/flores200.tar.gz"))
    parser.add_argument("--models-dir", type=Path, default=Path("research-data/models"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model", choices=MODELS, required=True)
    parser.add_argument("--split", choices=("dev", "devtest"), required=True)
    parser.add_argument("--directions", choices=DIRECTIONS, nargs="+", required=True)
    parser.add_argument("--device", choices=("cpu", "cuda"), required=True)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--beams", type=int, default=1)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    if args.batch_size < 1 or args.beams < 1 or (args.limit is not None and args.limit < 1):
        parser.error("Batch size, beam count and optional limit must be positive")
    run(args)


if __name__ == "__main__":
    main()
