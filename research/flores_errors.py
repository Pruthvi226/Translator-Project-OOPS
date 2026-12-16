"""Measure observable translation errors and source-side slices on saved predictions."""
import argparse
import json
from pathlib import Path

from backend.app.services.quality_features import numbers
from research.flores_routing import paths, read_pairs
from research.qe.data import canonical, digest, write_json


def analyze(root, output):
    files = paths(root, "devtest")
    paired, _, light, heavy = read_pairs(files)
    alternatives = [json.loads(line) for line in files[1].read_bytes().splitlines()]
    slices = {
        "all": lambda source: True,
        "source_has_numbers": lambda source: bool(numbers(source)),
        "source_over_30_words": lambda source: len(source.split()) > 30,
    }
    results = {}
    for name, include in slices.items():
        indices = [i for i, row in enumerate(paired) if include(row["source"])]
        report = {"examples": len(indices)}
        for label, rows, quality in (("marian", paired, light), ("nllb", alternatives, heavy)):
            report[label] = {
                "mean_segment_chrf_pp": float(quality[indices].mean()),
                "number_multiset_mismatches": sum(numbers(rows[i]["source"]) != numbers(rows[i]["hypothesis"])
                                                  for i in indices),
                "entire_source_copies": sum(canonical(rows[i]["source"]) == canonical(rows[i]["hypothesis"])
                                           for i in indices),
                "empty_outputs": sum(not rows[i]["hypothesis"] for i in indices),
            }
        results[name] = report
    write_json(output, {"slices": results, "prediction_sha256": [digest(path) for path in files],
                        "scope": "descriptive automatic error indicators, not bilingual annotations"})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    analyze(args.predictions, args.output)


if __name__ == "__main__":
    main()
