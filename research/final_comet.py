"""Score a deterministic external subset with a pinned offline COMET DA checkpoint."""
import argparse
import json
from importlib.metadata import version
from pathlib import Path

import numpy as np

from research.flores_routing import paired_interval
from research.multilingual import sample
from research.qe.data import digest, write_json


def evaluate(args):
    from comet import load_from_checkpoint

    model = load_from_checkpoint(str(args.checkpoint))
    routed_path = args.run / "routed-predictions.json"
    routed = json.loads(routed_path.read_bytes())
    args.out.mkdir(parents=True, exist_ok=True)
    reports, raw = {}, {}
    for direction in ("en-hi", "en-de"):
        light = json.loads((args.run / direction / f"marian-{direction[-2:]}" / "predictions.json").read_bytes())
        heavy = json.loads((args.run / direction / "nllb" / "predictions.json").read_bytes())
        sample_rows = samplelight = sample([dict(row, ranking_id=i, id=i) for i, row in enumerate(light)], args.limit)
        indices = [row["ranking_id"] for row in samplelight]
        outputs = {"light": [light[i]["hypothesis"] for i in indices], "heavy": [heavy[i]["hypothesis"] for i in indices],
                   **{name: [routed[direction][name][i] for i in indices] for name in ("pre", "sequential")}}
        scores = {}
        for name, translations in outputs.items():
            batch = [{"src": row["source"], "mt": hyp, "ref": row["reference"]}
                     for row, hyp in zip(sample_rows, translations, strict=True)]
            result = model.predict(batch, batch_size=args.batch, gpus=args.gpus, progress_bar=False, num_workers=0)
            scores[name] = np.asarray(result.scores)
        raw[direction] = {"ids": [light[i]["id"] for i in indices],
                          "scores": {key: values.tolist() for key, values in scores.items()}}
        reports[direction] = {name: {"mean": float(values.mean()),
                                     "delta_to_heavy": float((values - scores["heavy"]).mean()),
                                     "paired_document_interval": paired_interval(sample_rows, values - scores["heavy"])}
                              for name, values in scores.items()}
        print(direction, reports[direction], flush=True)
    raw_path = args.out / "per-segment.json"
    write_json(raw_path, raw)
    write_json(args.out / "report.json", {"metric": "Unbabel/wmt22-comet-da (reference required)",
                                         "license": "Apache-2.0", "revision": args.revision,
                                         "checkpoint_sha256": digest(args.checkpoint), "version": version("unbabel-comet"),
                                         "batch_size": args.batch, "gpus": args.gpus,
                                         "examples_per_direction": {pair: len(values["ids"]) for pair, values in raw.items()},
                                         "routed_predictions_sha256": digest(routed_path),
                                         "per_segment_sha256": digest(raw_path), "policies": reports})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--run", type=Path, default=Path("research-runs/final/external"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--limit", type=int, default=96)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--gpus", type=int, choices=(0, 1), default=1)
    args = parser.parse_args()
    if args.limit < 1 or args.batch < 1:
        parser.error("Sample and batch sizes must be positive")
    evaluate(args)


if __name__ == "__main__":
    main()
