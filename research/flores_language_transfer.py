"""Transfer a length-only escalation model from English–Hindi to English–German."""
import argparse
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from research.flores_routing import (ESCALATION, GAIN_BOUNDARY, classification, logit, paired_interval,
                                     paths, read_pairs, roles_for)
from research.qe.data import canonical, digest, write_json


def evaluate(root, output):
    dev_files = paths(root, "dev")
    dev_rows, x, y_light, y_heavy = read_pairs(dev_files)
    roles = roles_for(dev_rows)
    train, calibration = roles["train"], roles["calibration"]
    labels = y_heavy - y_light >= GAIN_BOUNDARY
    estimator = make_pipeline(StandardScaler(), LogisticRegression()).fit(x[train, :6], labels[train])
    calibration_scores = estimator.predict_proba(x[calibration, :6])[:, 1]
    platt = LogisticRegression().fit(logit(calibration_scores), labels[calibration])
    cutoff = float(np.quantile(platt.predict_proba(logit(calibration_scores))[:, 1], 1 - ESCALATION))

    test_files = [root / model / "devtest" / "en-de" / "predictions.jsonl" for model in ("marian-de", "nllb")]
    rows, x, y_light, y_heavy = read_pairs(test_files)
    dev_sources = {canonical(row["source"]) for row in dev_rows}
    dev_groups = {row["group"] for row in dev_rows}
    keep = np.asarray([canonical(row["source"]) not in dev_sources and row["group"] not in dev_groups for row in rows])
    rows = [row for row, eligible in zip(rows, keep, strict=True) if eligible]
    prediction = platt.predict_proba(logit(estimator.predict_proba(x[keep, :6])[:, 1]))[:, 1]
    gain = (y_heavy - y_light)[keep]
    route = prediction >= cutoff
    delta = (route.astype(float) - route.mean()) * gain
    test_labels = gain >= GAIN_BOUNDARY
    write_json(output, {"scope": "exploratory language and Marian checkpoint transfer within FLORES-200",
                        "train_direction": "en-hi", "test_direction": "en-de", "examples": len(rows),
                        "fit_examples": int(train.sum()), "calibration_examples": int(calibration.sum()),
                        "useful_escalation_training_prevalence": float(labels[train].mean()),
                        "useful_escalation_test_prevalence": float(test_labels.mean()),
                        "metrics": classification(test_labels, prediction),
                        "cutoff": cutoff, "escalation_fraction": float(route.mean()),
                        "marian_mean_chrf_pp": float(y_light[keep].mean()),
                        "nllb_mean_chrf_pp": float(y_heavy[keep].mean()),
                        "cascade_mean_chrf_pp": float((y_light[keep] + route * gain).mean()),
                        "delta_vs_matched_random": float(delta.mean()),
                        "delta_95_document_bootstrap": paired_interval(rows, delta),
                        "dev_prediction_sha256": [digest(path) for path in dev_files],
                        "test_prediction_sha256": [digest(path) for path in test_files],
                        "implementation_sha256": digest(Path(__file__))})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    evaluate(args.predictions, args.output)


if __name__ == "__main__":
    main()
