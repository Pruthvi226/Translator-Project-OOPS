"""Freeze and evaluate a classical serving candidate against a neural run."""
import json
from pathlib import Path

import numpy as np
from scipy.special import expit
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss

from backend.app.services.quality_features import score

from .data import digest, load_partition, write_json


def freeze(data, classical, neural, output):
    data, classical, neural = map(Path, (data, classical, neural))
    dataset = digest(data / "manifest.json")
    fit = json.loads((classical / "fit.json").read_text())
    neural_fit = json.loads((neural / "fit.json").read_text())
    if fit["dataset_sha256"] != dataset or neural_fit["config"]["dataset"] != dataset:
        raise ValueError("Training runs point to different data")
    if fit["selected_classical"] != "structural":
        raise ValueError("Sparse validation winner needs an evaluation export before this comparison")
    files = {"dataset": data / "manifest.json", "classical_fit": classical / "fit.json",
             "classical_model": classical / "structural.json", "neural_fit": neural / "fit.json",
             "neural_model": neural / "best.pt"}
    hashes = {key: digest(path) for key, path in files.items()}
    if hashes["classical_model"] != fit["structural_sha256"] or hashes["neural_model"] != neural_fit["best_sha256"]:
        raise ValueError("An artifact changed after fitting")
    write_json(output, {"schema": 1, "metric": "paired delta AP", "bootstrap_seed": 17,
                        "replicates": 10_000, "hashes": hashes})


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


def evaluate(data, classical, neural, frozen, output):
    import torch

    from .neural import build, predict

    data, classical, neural = map(Path, (data, classical, neural))
    protocol = json.loads(Path(frozen).read_text())
    verify = Path(output).with_suffix(".verification.json")
    freeze(data, classical, neural, verify)
    if json.loads(verify.read_text()) != protocol:
        raise ValueError("Frozen inputs or evaluation protocol changed")
    verify.unlink()
    model_spec = json.loads((neural / "fit.json").read_text())
    conf = model_spec["config"]
    model, tokenizer = build(conf["checkpoint"], conf["revision"], conf["fixture"], conf["layers"])
    model.load_state_dict(torch.load(neural / "best.pt", map_location="cpu", weights_only=True))
    rows = load_partition(data, "test")
    if {r.label for r in rows} != {0, 1}:
        raise ValueError("Test partition requires both classes")
    labels = np.array([r.label for r in rows])
    artifact = json.loads((classical / "structural.json").read_text())
    base = np.array([score(artifact, r.source, r.hypothesis) for r in rows])
    neural_prediction = expit(predict(model, tokenizer, rows, "cpu", conf["microbatch"])
                              / model_spec["temperature"])

    def metrics(values):
        return {"ap": float(average_precision_score(labels, values)),
                "brier": float(brier_score_loss(labels, values)), "log_loss": float(log_loss(labels, values))}

    baseline, candidate = metrics(base), metrics(neural_prediction)
    output = Path(output)
    if output.exists():
        raise ValueError("Evaluation output already exists; preserve the original result")
    write_json(output, {"scope": artifact["scope"], "freeze_sha256": digest(frozen), "n": len(rows),
                        "prevalence": float(labels.mean()), "classical": baseline, "neural": candidate,
                        "delta_ap": candidate["ap"] - baseline["ap"],
                        "paired_bootstrap": paired_interval([r.group for r in rows], labels, base,
                                                            neural_prediction, protocol["replicates"],
                                                            protocol["bootstrap_seed"])})
