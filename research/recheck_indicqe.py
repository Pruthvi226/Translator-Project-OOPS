"""Restore classical exports and independently rescore the historical IndicQE holdout."""
import argparse
import json
from importlib.metadata import version
from pathlib import Path

import numpy as np
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score

from backend.app.services.quality_features import score
from research.qe.classical import score_sparse
from research.qe.data import digest, load_partition, write_json
from research.qe.evaluate import paired_interval


def recheck(data, trained, output):
    fit = json.loads((trained / "fit.json").read_bytes())
    if digest(data / "manifest.json") != fit["dataset_sha256"]:
        raise ValueError("Prepared manifest differs from the training run")
    rows = load_partition(data, "test")
    labels = np.asarray([row.label for row in rows])
    groups = [row.group for row in rows]
    predictions = {}
    metrics = {}
    for name in ("structural", "char_tfidf"):
        path = trained / f"{name}.json"
        if digest(path) != fit[f"{name}_sha256"]:
            raise ValueError(f"Checkpoint mismatch for {name}")
        artifact = json.loads(path.read_bytes())
        scores = (score_sparse(artifact, rows) if name == "char_tfidf" else
                  np.asarray([score(artifact, row.source, row.hypothesis) for row in rows]))
        predictions[name] = scores
        accept = scores < artifact["threshold"]
        metrics[name] = {"ap": float(average_precision_score(labels, scores)),
                         "roc_auc": float(roc_auc_score(labels, scores)),
                         "brier": float(brier_score_loss(labels, scores)),
                         "log_loss": float(log_loss(labels, scores)), "coverage": float(accept.mean()),
                         "observed_low_da_among_accepted": float(labels[accept].mean()) if any(accept) else None}
    output.mkdir(parents=True, exist_ok=True)
    prediction_path = output / "predictions.json"
    write_json(prediction_path, [{"id": row.row_id, "group": row.group, "label": row.label,
                                  **{name: float(scores[index]) for name, scores in predictions.items()}}
                                 for index, row in enumerate(rows)])
    write_json(output / "report.json", {
        "scope": "reproduction on the historical publisher-held-out IndicQE-APE English–Hindi cohort",
        "fit": fit, "fit_sha256": digest(trained / "fit.json"), "prediction_sha256": digest(prediction_path),
        "counts": {role: len(load_partition(data, role)) for role in ("train", "validation", "calibration", "test")},
        "prevalence": float(labels.mean()), "metrics": metrics, "bootstrap_seed": 17,
        "char_minus_structural_ap": metrics["char_tfidf"]["ap"] - metrics["structural"]["ap"],
        "paired_delta": paired_interval(groups, labels, predictions["structural"], predictions["char_tfidf"], 3000, 17),
        "packages": {name: version(name) for name in ("numpy", "scipy", "scikit-learn", "pyarrow")},
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "trained", "output"):
        parser.add_argument(name, type=Path)
    recheck(**vars(parser.parse_args()))


if __name__ == "__main__":
    main()
