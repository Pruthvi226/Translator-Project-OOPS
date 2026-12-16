"""Freeze and evaluate a classical serving candidate against a neural run."""
import json
from pathlib import Path

import numpy as np
from scipy.special import expit
from sklearn.metrics import (
    average_precision_score, brier_score_loss, confusion_matrix, f1_score, log_loss,
    precision_recall_curve, precision_score, recall_score, roc_auc_score,
)

from backend.app.services.quality_features import score

from .classical import score_sparse
from .data import digest, load_partition, write_json


def freeze(data, classical, neural, output):
    data, classical, neural = map(Path, (data, classical, neural))
    dataset = digest(data / "manifest.json")
    fit = json.loads((classical / "fit.json").read_bytes())
    neural_fit = json.loads((neural / "fit.json").read_bytes())
    if fit["dataset_sha256"] != dataset or neural_fit["config"]["dataset"] != dataset:
        raise ValueError("Training runs point to different data")
    selected = fit["selected_classical"]
    if selected not in ("structural", "char_tfidf"):
        raise ValueError("Unknown selected classical baseline")
    if Path(output).exists():
        raise ValueError("Freeze output already exists")
    files = {"dataset": data / "manifest.json", "classical_fit": classical / "fit.json",
             "classical_model": classical / f"{selected}.json", "neural_fit": neural / "fit.json",
             "neural_model": neural / "best.pt"}
    hashes = {key: digest(path) for key, path in files.items()}
    if hashes["classical_model"] != fit[f"{selected}_sha256"] or hashes["neural_model"] != neural_fit["best_sha256"]:
        raise ValueError("An artifact changed after fitting")
    write_json(output, {"schema": 1, "metric": "paired delta AP", "bootstrap_seed": 17,
                        "replicates": 10_000, "minimum_effect": 0.03, "hashes": hashes})


def paired_interval(groups, labels, baseline, candidate, replicates, seed):
    unique, ids = np.unique(groups, return_inverse=True)
    clusters = [np.flatnonzero(ids == i) for i in range(len(unique))]
    rng = np.random.default_rng(seed)
    deltas = []
    for _ in range(replicates):
        sample = np.concatenate([clusters[i] for i in rng.integers(len(clusters), size=len(clusters))])
        y = labels[sample]
        if y.min() == y.max():
            continue
        deltas.append(average_precision_score(y, candidate[sample]) -
                      average_precision_score(y, baseline[sample]))
    return {"interval_95": np.quantile(deltas, [0.025, 0.975]).tolist() if deltas else None,
            "valid_replicates": len(deltas), "clusters": len(clusters)}


def evaluate(data, classical, neural, frozen, output, device="cpu"):
    import torch

    from .neural import build, predict

    data, classical, neural = map(Path, (data, classical, neural))
    protocol = json.loads(Path(frozen).read_bytes())
    from tempfile import TemporaryDirectory

    output = Path(output)
    if output.exists():
        raise ValueError("Evaluation output already exists; preserve the original result")
    with TemporaryDirectory() as directory:
        verify = Path(directory) / "verify.json"
        freeze(data, classical, neural, verify)
        if json.loads(verify.read_bytes()) != protocol:
            raise ValueError("Frozen inputs or evaluation protocol changed")
    model_spec = json.loads((neural / "fit.json").read_bytes())
    conf = model_spec["config"]
    model, tokenizer = build(conf["checkpoint"], conf["revision"], conf["fixture"], conf["layers"])
    model.load_state_dict(torch.load(neural / "best.pt", map_location="cpu", weights_only=True))
    model.to(device)
    rows = load_partition(data, "test")
    if {r.label for r in rows} != {0, 1}:
        raise ValueError("Test partition requires both classes")
    labels = np.array([r.label for r in rows])
    selected = json.loads((classical / "fit.json").read_bytes())["selected_classical"]
    artifact = json.loads((classical / f"{selected}.json").read_bytes())
    base = (score_sparse(artifact, rows) if selected == "char_tfidf"
            else np.array([score(artifact, r.source, r.hypothesis) for r in rows]))
    raw_logits = predict(model, tokenizer, rows, device, conf["microbatch"])
    neural_prediction = expit(raw_logits / model_spec["temperature"])

    def metrics(values, cutoff):
        order = np.argsort(values, kind="stable")
        bins = [{"n": int(len(indices)), "mean_risk": float(values[indices].mean()),
                 "poor_fraction": float(labels[indices].mean())}
                for indices in np.array_split(order, min(10, len(order)))]
        accepted = values <= cutoff
        flagged = ~accepted
        precision, recall, _ = precision_recall_curve(labels, values)
        # Use whole equal-score groups so arbitrary row order cannot change selective risk.
        ends = np.r_[np.flatnonzero(np.diff(values[order])), len(order) - 1]
        risk = np.cumsum(labels[order])[ends] / (ends + 1)
        coverage = (ends + 1) / len(order)
        points = np.unique(np.linspace(0, len(ends) - 1, min(100, len(ends)), dtype=int))
        return {"ap": float(average_precision_score(labels, values)),
                "roc_auc": float(roc_auc_score(labels, values)),
                "macro_f1": float(f1_score(labels, flagged, average="macro")),
                "precision": float(precision_score(labels, flagged, zero_division=0)),
                "recall": float(recall_score(labels, flagged, zero_division=0)),
                "confusion_matrix": confusion_matrix(labels, flagged, labels=[0, 1]).tolist(),
                "pr_curve": {"precision": precision.tolist(), "recall": recall.tolist()},
                "aurc": float(np.diff(np.r_[0, coverage]) @ risk),
                "risk_coverage": {"coverage": coverage[points].tolist(), "risk": risk[points].tolist()},
                "brier": float(brier_score_loss(labels, values)), "log_loss": float(log_loss(labels, values)),
                "ece": sum(item["n"] * abs(item["mean_risk"] - item["poor_fraction"]) for item in bins) / len(labels),
                "reliability_bins": bins, "cutoff": cutoff, "coverage": float(accepted.mean()),
                "selective_risk": float(labels[accepted].mean()) if accepted.any() else None}

    baseline = metrics(base, artifact["threshold"])
    candidate = metrics(neural_prediction, model_spec["threshold"])
    raw_cutoff = float(expit(np.log(model_spec["threshold"] / (1 - model_spec["threshold"]))
                              * model_spec["temperature"])) if 0 < model_spec["threshold"] < 1 else model_spec["threshold"]
    uncalibrated = metrics(expit(raw_logits.astype("float64")), raw_cutoff)
    scope = json.loads((data / "manifest.json").read_bytes())["evidence"]["scope"]
    write_json(output, {"scope": scope, "selected_classical": selected, "freeze_sha256": digest(frozen), "n": len(rows),
                        "prevalence": float(labels.mean()), "classical": baseline, "neural": candidate, "neural_uncalibrated": uncalibrated,
                        "delta_ap": candidate["ap"] - baseline["ap"],
                        "paired_bootstrap": paired_interval([r.group for r in rows], labels, base,
                                                            neural_prediction, protocol["replicates"],
                                                            protocol["bootstrap_seed"])})
