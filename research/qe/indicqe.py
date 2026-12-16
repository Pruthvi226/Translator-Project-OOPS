"""Adapt the publisher's pinned English–Hindi IndicQE-APE release."""
import json
import math
from pathlib import Path

from .data import digest, write_json

REVISION = "8ceab5326565ec674ab7b2262e1dee0aeed46804"
SOURCE = "https://huggingface.co/datasets/surrey-nlp/IndicQE-APE"


def convert(raw, output):
    from pyarrow.parquet import ParquetFile

    raw, output = Path(raw), Path(output)
    output.mkdir(parents=True, exist_ok=False)
    raw_hashes, counts = {}, {}
    for split in ("train", "validation", "test"):
        path = raw / f"{split}.parquet"
        raw_hashes[split] = digest(path)
        destination = output / ("test.jsonl" if split == "test" else "development.jsonl")
        counts[split] = 0
        fields = ["uid", "language_pair", "sources", "source", "mt", "has_da",
                  "da_z_mean", "n_annotators", "da_conflict", "domain"]
        with destination.open("a", encoding="utf-8") as stream:
            for batch in ParquetFile(path).iter_batches(columns=fields):
                for row in batch.to_pylist():
                    rating = row["da_z_mean"]
                    if (row["language_pair"] != "en-hi" or not row["has_da"]
                            or rating is None or not math.isfinite(rating)
                            or "wmt-qe-da" not in (row["sources"] or "").split(",")):
                        continue
                    canonical = {
                        "dataset_id": "surrey-nlp/IndicQE-APE", "revision": REVISION,
                        "row_id": row["uid"], "source": row["source"], "hypothesis": row["mt"],
                        "score_std": rating, "domain": row["domain"] or "",
                        "label_provenance": row["sources"], "annotator_count": row["n_annotators"],
                        "label_conflict": row["da_conflict"],
                    }
                    stream.write(json.dumps(canonical, ensure_ascii=False, allow_nan=False) + "\n")
                    counts[split] += 1
    write_json(output / "evidence.json", {
        "scope": "licensed_research", "provenance": f"{SOURCE}/tree/{REVISION}/data/pairs/en-hi",
        "permission": f"CC BY 4.0 for this language pair per {SOURCE}#licence; "
                      "cite Kanojia et al. (WMT 2026) and the constituent QE releases.",
        "score_definition": "Publisher WMT-linked segment DA z-mean, positive risk below -0.5.",
        "revision": REVISION, "input_counts": counts, "raw_sha256": raw_hashes,
        "input_sha256": {key: digest(output / f"{key}.jsonl") for key in ("development", "test")},
    })
