"""Compare saved batch-size pilots on their exact shared complete prefix."""
import argparse
import json
from pathlib import Path

from research.multilingual import summarize
from research.qe.data import digest, write_json


def compare(small, large, output):
    directories = (small, large)
    manifests = [json.loads((path / "manifest.json").read_bytes()) for path in directories]
    for field in ("dataset_sha256", "model_files_sha256", "direction", "split", "device", "dtype",
                  "num_beams", "input_token_limit", "new_token_limit", "packages"):
        if manifests[0][field] != manifests[1][field]:
            raise ValueError(f"Batch comparison configuration differs for {field}")
    batches = [sorted(path.glob("batch-*.json")) for path in directories]
    sizes = [manifest["batch_size"] for manifest in manifests]
    counts = [len(paths) * size for paths, size in zip(batches, sizes, strict=True)]
    shared = min(counts) // max(sizes) * max(sizes)
    if not shared or shared % min(sizes):
        raise ValueError("Insufficient predictions for full, matched batches")
    selected = [paths[:shared // size] for paths, size in zip(batches, sizes, strict=True)]
    rows = [[row for path in paths for row in json.loads(path.read_bytes())] for paths in selected]
    for left, right in zip(*rows, strict=True):
        if any(left[field] != right[field] for field in ("id", "source", "reference")):
            raise ValueError("Pilot examples do not match")
    summaries = [summarize(predictions) for predictions in rows]
    throughput = [summary["warm_examples_per_second"] for summary in summaries]
    write_json(output, {"examples": shared, "batch_sizes": sizes,
                        "exact_hypothesis_agreement": sum(left["hypothesis"] == right["hypothesis"]
                                                          for left, right in zip(*rows, strict=True)) / shared,
                        "throughput_improvement_factor": throughput[1] / throughput[0],
                        "runs": summaries, "batch_sha256": [[digest(path) for path in paths] for paths in selected],
                        "manifest_sha256": [digest(path / "manifest.json") for path in directories]})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("small", "large", "output"):
        parser.add_argument(name, type=Path)
    compare(**vars(parser.parse_args()))


if __name__ == "__main__":
    main()
