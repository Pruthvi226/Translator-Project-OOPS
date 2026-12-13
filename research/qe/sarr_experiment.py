"""Run exploratory SARR with disjoint development roles and label-hidden target prediction."""
import argparse
import json
import subprocess
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.special import expit, logit
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss

from .classical import calibrate, sparse_logits
from .data import digest, load_partition, write_json
from .sarr import (blend, em_prior, gate_features, prior_correct, probabilities,
                   risk_threshold, selective, shift_distance, soft_bbse, train_gate)

SEED = 17
GRID = [0.025, 0.05, 0.075, 0.1, 0.15, 0.2, 0.3]
BUDGETS = [0.05, 0.10, 0.20]
BATCH_SIZE = 40


def grouped_roles(rows, rng):
    # One candidate per group keeps the inferential unit consistent.
    representatives = {}
    for row in rows:
        representatives.setdefault(row.group, row)
    groups = sorted(representatives)
    partitions = np.array_split(rng.permutation(groups), 4)
    return [[representatives[group] for group in partition] for partition in partitions]


def metrics(y, p):
    return {"ap": float(average_precision_score(y, p)), "brier": float(brier_score_loss(y, p)),
            "log_loss": float(log_loss(y, probabilities(p), labels=[0, 1]))}


def sample_indices(labels, prevalence, rng):
    positives = round(prevalence * BATCH_SIZE)
    return rng.permutation(np.concatenate([
        rng.choice(np.flatnonzero(labels == 1), positives, replace=False),
        rng.choice(np.flatnonzero(labels == 0), BATCH_SIZE - positives, replace=False),
    ]))


def experiment(data, classical, neural, output, device):
    import torch

    from .neural import build, predict

    rng = np.random.default_rng(SEED)
    fit = json.loads((neural / "fit.json").read_bytes())
    config = fit["config"]
    identity = digest(data / "manifest.json")
    sparse = classical / "char_tfidf.json"
    fit_classical = json.loads((classical / "fit.json").read_bytes())
    if (config["dataset"] != identity or fit["best_sha256"] != digest(neural / "best.pt")
            or fit_classical["dataset_sha256"] != identity or fit_classical["char_tfidf_sha256"] != digest(sparse)):
        raise ValueError("Experiment artifacts must match the prepared dataset and fit metadata")
    model, tokenizer = build(config["checkpoint"], config["revision"], config["fixture"], config["layers"])
    model.load_state_dict(torch.load(neural / "best.pt", weights_only=True, map_location="cpu"))
    model.to(device)
    artifact = json.loads(sparse.read_bytes())
    roles = grouped_roles(load_partition(data, "calibration"), rng)
    scores = []
    for rows in roles:
        classical_scores = expit(sparse_logits(artifact, rows))
        neural_scores = expit(predict(model, tokenizer, rows, device, config["microbatch"]))
        scores.append((classical_scores, neural_scores, np.array([row.label for row in rows])))

    c_meta, n_meta, y_meta = scores[0]
    # A mean/std distance from the meta split is local evidence of unusual scores.
    center, scale = c_meta.mean(), max(c_meta.std(), .01)

    def features(c, n):
        return gate_features(c, n, np.abs(c - center) / scale)

    fixed = min(np.linspace(0, 1, 11), key=lambda w: metrics(y_meta, w * c_meta + (1 - w) * n_meta)["log_loss"])
    stack = LogisticRegression().fit(np.column_stack([logit(probabilities(c_meta)), logit(probabilities(n_meta))]), y_meta)
    gate = train_gate(features(c_meta, n_meta), c_meta, n_meta, y_meta)
    no_shift = train_gate(gate_features(c_meta, n_meta), c_meta, n_meta, y_meta)
    no_disagreement = train_gate(features(c_meta, n_meta)[:, [0, 1, 2, 4]], c_meta, n_meta, y_meta)

    def variants(c, n):
        return {
            "classical": c, "neural": n, "equal": (c + n) / 2,
            "fixed": fixed * c + (1 - fixed) * n,
            "stack": stack.predict_proba(np.column_stack([logit(probabilities(c)), logit(probabilities(n))]))[:, 1],
            "gate": blend(gate, features(c, n), c, n),
            "gate_without_shift": blend(no_shift, gate_features(c, n), c, n),
            "gate_without_disagreement": blend(no_disagreement, features(c, n)[:, [0, 1, 2, 4]], c, n),
        }

    c_cal, n_cal, y_cal = scores[1]
    reference_gate = variants(c_cal, n_cal)["gate"]
    slope, offset = calibrate(logit(probabilities(reference_gate)), y_cal)

    def calibrated(p):
        return expit(slope * logit(probabilities(p)) + offset)

    reference = calibrated(reference_gate)
    prior = float(y_cal.mean())
    null_distances = [shift_distance(reference, rng.choice(reference, BATCH_SIZE, replace=False)) for _ in range(200)]
    alarm = float(np.quantile(null_distances, .95))
    c_risk, n_risk, y_risk = scores[2]
    risk_scores = calibrated(variants(c_risk, n_risk)["gate"])
    thresholds = {str(b): risk_threshold(risk_scores, y_risk, b, GRID, alpha=.05 / len(BUDGETS)) for b in BUDGETS}
    c_eval, n_eval, y_eval = scores[3]
    versions = variants(c_eval, n_eval)
    base = calibrated(versions["gate"])
    fusion = {name: metrics(y_eval, p) for name, p in (versions | {"calibrated_gate": base}).items()}

    scenarios = {}
    for target in (prior, .25, .5):
        measured = defaultdict(list)
        for _ in range(100):
            take = sample_indices(y_eval, target, rng)
            p, y = base[take], y_eval[take]
            distance = shift_distance(reference, p)
            measured["alarm"].append(distance > alarm)
            measured["js"].append(distance)
            estimates = {"bbse": soft_bbse(reference, y_cal, p), "em": em_prior(p, prior)}
            for name, estimate in estimates.items():
                measured[f"{name}_available"].append(estimate is not None)
                if estimate is not None:
                    measured[f"{name}_prior"].append(estimate)
                applied = prior_correct(p, prior, estimate) if estimate is not None and distance > alarm else p
                measured[f"{name}_brier"].append(brier_score_loss(y, applied))
            measured["uncorrected_brier"].append(brier_score_loss(y, p))
            measured["oracle_brier"].append(brier_score_loss(y, prior_correct(p, prior, y.mean())))
        scenarios[f"{target:.3f}"] = {key: float(np.mean(values)) for key, values in measured.items()}
    difference = (base - y_eval) ** 2 - (versions["classical"] - y_eval) ** 2
    bootstrap = difference[rng.integers(len(y_eval), size=(10_000, len(y_eval)))].mean(axis=1)
    selection = {budget: selective(base, y_eval, spec["threshold"] if spec else None)
                 for budget, spec in thresholds.items()}
    write_json(output, {
        "schema": 1, "scope": "exploratory_development_only", "seed": SEED,
        "git_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "data_sha256": identity, "classical_sha256": digest(sparse), "neural_sha256": fit["best_sha256"],
        "neural_config": config, "roles": dict(zip(("meta", "calibration", "risk", "evaluation"), map(len, roles))),
        "source_prior": prior, "evaluation_prior": float(y_eval.mean()), "fixed_classical_weight": float(fixed),
        "js_alarm": alarm, "batch_size": BATCH_SIZE, "repetitions": 100,
        "fusion": fusion, "controlled_prior_scenarios": scenarios,
        "thresholds": thresholds, "selective": selection,
        "paired_brier_gate_minus_raw_classical": {
            "difference": float(difference.mean()), "interval_95": np.quantile(bootstrap, [.025, .975]).tolist(),
            "bootstrap_replicates": len(bootstrap),
        },
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "classical", "neural", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    experiment(**vars(parser.parse_args()))
