"""Summarize aggregate exploratory error slices without exporting candidate text."""
import argparse
import json
import re
from pathlib import Path

import numpy as np
from scipy.special import expit
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss

from .classical import calibrate, score_sparse
from .data import canonical, digest, load_partition, write_json


def analyze(data, classical, neural, frozen, output, device):
    import torch

    from .evaluate import freeze
    from .neural import build, predict

    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as directory:
        check = Path(directory) / "freeze.json"
        freeze(data, classical, neural, check)
        if digest(check) != digest(frozen):
            raise ValueError("Slice analysis requires the frozen model and data")
    artifact = json.loads((classical / "char_tfidf.json").read_bytes())
    selected = json.loads((classical / "fit.json").read_bytes())["selected_classical"]
    if selected != "char_tfidf":
        raise ValueError("This replication's slice analysis requires the selected character model")
    fit = json.loads((neural / "fit.json").read_bytes())
    config = fit["config"]
    model, tokenizer = build(config["checkpoint"], config["revision"], config["fixture"], config["layers"])
    model.load_state_dict(torch.load(neural / "best.pt", map_location="cpu", weights_only=True))
    rows = load_partition(data, "test")
    labels = np.array([row.label for row in rows])
    baseline = score_sparse(artifact, rows)
    model.to(device)
    logits = predict(model, tokenizer, rows, device, config["microbatch"])
    candidate = expit(logits / fit["temperature"])
    calibration = load_partition(data, "calibration")
    calibration_logits = predict(model, tokenizer, calibration, device, config["microbatch"])
    calibration_labels = np.array([row.label for row in calibration])
    slope, offset = calibrate(calibration_logits, calibration_labels)
    isotonic = IsotonicRegression(out_of_bounds="clip").fit(calibration_logits, calibration_labels)
    calibration_sensitivity = {}
    for name, probabilities in (
        ("raw", expit(logits.astype(float))), ("temperature", candidate),
        ("platt", expit(slope * logits.astype(float) + offset)),
        ("isotonic", isotonic.predict(logits).astype(float)),
    ):
        calibration_sensitivity[name] = {
            "ap": float(average_precision_score(labels, probabilities)),
            "brier": float(brier_score_loss(labels, probabilities)),
            "log_loss": float(log_loss(labels, probabilities)),
        }
    scopes = {}

    def assign(key, index):
        scopes.setdefault(key, []).append(index)

    def numbers(text):
        return sorted(re.findall(r"\d+", canonical(text)))

    for index, row in enumerate(rows):
        assign("domain/" + (row.domain or "unspecified"), index)
        if len(row.source.split()) >= 25:
            assign("proxy/long_source_25_tokens", index)
        if numbers(row.source) != numbers(row.hypothesis):
            assign("proxy/digit_sequence_mismatch", index)
        if re.search(r"[a-zA-Z]", row.hypothesis) and re.search(r"[\u0900-\u097f]", row.hypothesis):
            assign("proxy/mixed_latin_devanagari", index)
        if row.label_conflict:
            assign("annotation/da_conflict", index)

    results = {}
    for key, indices in sorted(scopes.items()):
        actual = labels[indices]
        entry = {"n": len(indices), "positive_fraction": float(actual.mean())}
        if len(indices) >= 20 and np.unique(actual).size == 2:
            for model_name, values in (("classical", baseline), ("neural", candidate)):
                entry[model_name] = {"ap": float(average_precision_score(actual, values[indices])),
                                     "brier": float(brier_score_loss(actual, values[indices]))}
        results[key] = entry
    write_json(output, {"analysis": "posthoc_descriptive", "freeze_sha256": digest(frozen),
                        "split_prevalence": {split: float(np.mean([row.label for row in load_partition(data, split)]))
                                             for split in ("train", "validation", "calibration", "test")},
                        "calibration_sensitivity": calibration_sensitivity, "slices": results})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("data", "classical", "neural", "frozen", "output"):
        parser.add_argument(field, type=Path)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    analyze(**vars(parser.parse_args()))
