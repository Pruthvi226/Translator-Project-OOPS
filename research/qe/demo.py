"""Create intentionally trivial, synthetic bilingual fixtures for pipeline smoke tests."""
import json
from pathlib import Path

from .data import digest, write_json


def create_demo(directory):
    root = Path(directory)
    root.mkdir(parents=True, exist_ok=False)
    hashes = {}
    for partition, start, size in (("development", 1, 30), ("test", 101, 10)):
        path = root / f"{partition}.jsonl"
        with path.open("w", encoding="utf-8") as stream:
            for n in range(start, start + size):
                for suffix, candidate, score in (
                    ("valid", f"कमरा संख्या {n} उपलब्ध है।", 0.8),
                    ("wrong", f"Room {n + 700} is available.", -1.2),
                ):
                    row = {"dataset_id": "synthetic-room-fixture", "revision": "1",
                           "row_id": f"{n}-{suffix}", "source": f"Room {n} is available.",
                           "hypothesis": candidate, "score_std": score, "document_id": str(n)}
                    stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        hashes[partition] = digest(path)
    write_json(root / "evidence.json", {
        "scope": "synthetic_smoke", "input_sha256": hashes,
        "permission": "Original generated fixture for regression and smoke testing.",
        "score_definition": "Artificial labels encode an obvious script and numeric discrepancy.",
        "provenance": "research.qe.demo:create_demo",
    })
