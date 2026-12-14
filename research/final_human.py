"""Prepare blinded local review packets and a separately held assignment key."""
import argparse
import hashlib
import json
import random
from pathlib import Path

from research.multilingual import sample
from research.qe.data import write_json


def prepare(root, out, per_direction):
    out.mkdir(parents=True, exist_ok=True)
    routed = json.loads((root / "routed-predictions.json").read_bytes())
    blinded, key = [], {}
    rng = random.Random(577)
    for pair in ("en-hi", "en-de"):
        light = json.loads((root / pair / f"marian-{pair[-2:]}" / "predictions.json").read_bytes())
        heavy = json.loads((root / pair / "nllb" / "predictions.json").read_bytes())
        indices = {r["id"]: i for i, r in enumerate(light)}
        for row in sample(light, per_direction):
            index = indices[row["id"]]
            if row["id"] != heavy[index]["id"]:
                raise ValueError("Misaligned human-study candidates")
            item_id = hashlib.sha256(f"{pair}:{row['id']}".encode()).hexdigest()[:16]
            by_output = {}
            for label, candidate in {
                "standalone_light": row["hypothesis"], "standalone_heavy": heavy[index]["hypothesis"],
                "frozen_source_only": routed[pair]["pre"][index],
                "frozen_sequential": routed[pair]["sequential"][index],
                **({"historical_logistic": routed[pair]["prior_logistic"][index]} if pair == "en-hi" else {}),
            }.items():
                by_output.setdefault(candidate, []).append(label)
            choices = list(by_output)
            rng.shuffle(choices)
            candidates = []
            for position, candidate in enumerate(choices, 1):
                opaque = f"{item_id}-{position}"
                candidates.append({"candidate_id": opaque, "translation": candidate})
                key[opaque] = by_output[candidate]
            blinded.append({"item_id": item_id, "pair": pair, "source": row["source"],
                            "reference": row["reference"], "candidates": candidates})
    rng.shuffle(blinded)
    write_json(out / "reviewer-packet.json", blinded)
    write_json(out / "analyst-key.json", key)
    print(f"Prepared {len(blinded)} source items and {len(key)} distinct displayed candidates")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("research-runs/final/external"))
    parser.add_argument("--out", type=Path, default=Path("research-runs/final/human-review"))
    parser.add_argument("--per-direction", type=int, default=100)
    args = parser.parse_args()
    if args.per_direction < 1:
        parser.error("Expected a positive sample size")
    prepare(args.root, args.out, args.per_direction)


if __name__ == "__main__":
    main()
