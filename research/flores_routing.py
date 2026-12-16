"""Fit and freeze a reference-free escalation policy on FLORES-200 development predictions."""
import argparse
import hashlib
import json
import time
from importlib.metadata import version
from pathlib import Path

import joblib
import numpy as np
from sacrebleu.metrics import CHRF
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from backend.app.services.quality_features import features
from research.qe.data import canonical, digest, write_json

SEEDS = (17, 29, 43)
ESCALATION = 0.30
GAIN_BOUNDARY = 5.0
QUALITY_BOUNDARY = 40.0


def paths(root, split):
    return [root / model / split / "en-hi" / "predictions.jsonl" for model in ("marian-hi", "nllb")]


def read_pairs(files):
    metric = CHRF(word_order=2)
    inputs = [[json.loads(line) for line in path.read_bytes().splitlines()] for path in files]
    rows = []
    for light, heavy in zip(*inputs, strict=True):
        for key in ("id", "source", "reference", "group", "domain"):
            if light[key] != heavy[key]:
                raise ValueError(f"Unpaired prediction field {key}")
        scores = [metric.sentence_score(row["hypothesis"], [row["reference"]]).score
                  if row["hypothesis"] else 0.0 for row in (light, heavy)]
        rows.append(({**light, "heavy_returned": bool(heavy["hypothesis"])}, scores))
    data = np.asarray([features(r["source"], r["hypothesis"]) for r, _ in rows])
    light, heavy = np.asarray([scores for _, scores in rows]).T
    return [r for r, _ in rows], data, light, heavy


def roles_for(rows):
    # Join both document and normalized-source links before assigning any role.
    parents = {}

    def root(key):
        parents.setdefault(key, key)
        while parents[key] != key:
            key = parents[key]
        return key

    for row in rows:
        source = root("source:" + canonical(row["source"]))
        group = root("document:" + row["group"])
        if source != group:
            parents[max(source, group)] = min(source, group)
    buckets = [int(hashlib.sha256(root("document:" + row["group"]).encode()).hexdigest(), 16) % 10
               for row in rows]
    buckets = np.array(buckets)
    return {"train": buckets < 6, "validation": (buckets >= 6) & (buckets < 8), "calibration": buckets >= 8}


def probabilities(models, features_matrix):
    return np.asarray([estimator.predict_proba(features_matrix)[:, 1] for estimator in models])


def logit(probability):
    clipped = np.clip(probability, 1e-6, 1 - 1e-6)
    return np.log(clipped / (1 - clipped)).reshape(-1, 1)


def calibrate(bundle, raw):
    return bundle["platt"].predict_proba(logit(raw))[:, 1]


def top_mask(scores, count):
    chosen = np.zeros(len(scores), dtype=bool)
    chosen[np.argsort(-scores, kind="stable")[:count]] = True
    return chosen


def fit(root, output):
    started = time.perf_counter()
    files = paths(root, "dev")
    development_hashes = [digest(path) for path in files]
    freeze = output / "freeze.json"
    artifact = output / "routing.joblib"
    if freeze.exists():
        frozen = json.loads(freeze.read_bytes())
        if (development_hashes != frozen["development_sha256"] or digest(artifact) != frozen["artifact_sha256"]
                or digest(Path(__file__)) != frozen["trainer_sha256"]):
            raise ValueError("Existing policy freeze does not match the inputs or trainer")
        return
    rows, data, light, heavy = read_pairs(files)
    roles = roles_for(rows)
    target = (heavy - light) >= GAIN_BOUNDARY
    train, valid, calibration = (roles[key] for key in ("train", "validation", "calibration"))
    candidates = {
        "logistic_lengths": [make_pipeline(StandardScaler(), LogisticRegression())],
        "logistic_structural": [make_pipeline(StandardScaler(), LogisticRegression())],
        "forest": [RandomForestClassifier(n_estimators=200, min_samples_leaf=12, random_state=s)
                   for s in SEEDS],
        "boosting": [HistGradientBoostingClassifier(max_iter=100, max_leaf_nodes=9, random_state=s)
                     for s in SEEDS],
    }
    validation = {}
    by_family = {}
    for name, models in candidates.items():
        columns = [0, 1, 2, 3, 4, 5] if name == "logistic_lengths" else list(range(data.shape[1]))
        inputs = data[:, columns]
        for estimator in models:
            estimator.fit(inputs[train], target[train])
        scores = probabilities(models, inputs[valid])
        validation[name] = {"ensemble_ap": float(average_precision_score(target[valid], scores.mean(axis=0))),
                            "per_fit_ap": [float(average_precision_score(target[valid], p)) for p in scores]}
        by_family[name] = columns
    family = max(validation, key=lambda name: validation[name]["ensemble_ap"])
    models, columns = candidates[family], by_family[family]
    prediction = probabilities(models, data[:, columns])
    raw = prediction.mean(axis=0)
    spread = prediction.std(axis=0)
    platt = LogisticRegression().fit(logit(raw[calibration]), target[calibration])
    isotonic = IsotonicRegression(out_of_bounds="clip").fit(raw[calibration], target[calibration])
    bundle = {"models": models, "columns": columns, "platt": platt, "isotonic": isotonic}
    calibrated = calibrate(bundle, raw)
    # Coefficients are compared on validation before estimating the final cutoff on calibration.
    count = int(ESCALATION * valid.sum())
    gains = (heavy - light)[valid]
    gamma_scores = {gamma: float(np.mean(gains * top_mask((calibrated + gamma * spread)[valid], count)))
                    for gamma in (0.0, 0.5, 1.0, 2.0)}
    gamma = max(gamma_scores, key=gamma_scores.get)
    route_score = calibrated + gamma * spread
    bundle["gamma"] = gamma
    bundle["cutoff"] = float(np.quantile(route_score[calibration], 1 - ESCALATION))
    output.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, artifact)
    manifest = {"development_sha256": development_hashes, "artifact_sha256": digest(artifact),
                "trainer_sha256": digest(Path(__file__)),
                "development_counts": {role: int(mask.sum()) for role, mask in roles.items()},
                "proxy_positive_counts": {role: int(sum(target[mask])) for role, mask in roles.items()},
                "validation": validation, "selected_family": family, "uncertainty_weights": gamma_scores,
                "selected_weight": gamma, "calibration_cutoff": bundle["cutoff"],
                "target_gain_points": GAIN_BOUNDARY, "calibration_escalation_target": ESCALATION,
                "validation_majority_ap": float(target[valid].mean()), "seed_values": SEEDS,
                "sklearn": version("scikit-learn"), "fit_seconds": time.perf_counter() - started,
                "mean_calibrated_dev_probability": float(calibrated.mean())}
    write_json(freeze, manifest)


def paired_interval(rows, delta):
    groups = {}
    for row, value in zip(rows, delta, strict=True):
        groups.setdefault(row["group"], []).append(value)
    sums = np.asarray([sum(values) for values in groups.values()])
    counts = np.asarray([len(values) for values in groups.values()])
    indices = np.random.default_rng(SEEDS[0]).integers(len(groups), size=(3000, len(groups)))
    return np.quantile(sums[indices].sum(axis=1) / counts[indices].sum(axis=1), [0.025, 0.975]).tolist()


def classification(target, score):
    return {"ap": float(average_precision_score(target, score)), "auc": float(roc_auc_score(target, score)),
            "brier": float(brier_score_loss(target, score)), "log_loss": float(log_loss(target, score))}


def evaluate(root, output):
    artifact = output / "routing.joblib"
    freeze = output / "freeze.json"
    manifest = json.loads(freeze.read_bytes())
    if digest(artifact) != manifest["artifact_sha256"]:
        raise ValueError("Routing artifact differs from its freeze")
    development = paths(root, "dev")
    if [digest(path) for path in development] != manifest["development_sha256"]:
        raise ValueError("Development predictions differ from their freeze")
    dev_rows, *_ = read_pairs(development)
    bundle = joblib.load(artifact)
    files = paths(root, "devtest")
    rows, data, light, heavy = read_pairs(files)
    dev_groups = {r["group"] for r in dev_rows}
    dev_sources = {canonical(r["source"]) for r in dev_rows}
    keep = np.array([r["group"] not in dev_groups and canonical(r["source"]) not in dev_sources for r in rows])
    rows = [row for row, eligible in zip(rows, keep, strict=True) if eligible]
    data, light, heavy = data[keep], light[keep], heavy[keep]
    probabilities_by_seed = probabilities(bundle["models"], data[:, bundle["columns"]])
    raw = probabilities_by_seed.mean(axis=0)
    calibrated = calibrate(bundle, raw)
    route_score = calibrated + bundle["gamma"] * probabilities_by_seed.std(axis=0)
    route = route_score >= bundle["cutoff"]
    count = int(route.sum())
    fraction = float(route.mean())
    gains = heavy - light
    target = gains >= GAIN_BOUNDARY
    matched_random = light + fraction * gains
    results = {}
    light_returned = [bool(r["hypothesis"]) for r in rows]
    heavy_returned = [r["heavy_returned"] for r in rows]
    expected_coverage_random = float(np.mean((1 - fraction) * np.asarray(light_returned)
                                             + fraction * np.asarray(heavy_returned)))
    for name, mask in {
        "always_marian": np.zeros(len(rows), dtype=bool),
        "always_nllb": np.ones(len(rows), dtype=bool),
        "matched_length": top_mask(data[:, 0], count),
        "matched_no_uncertainty": top_mask(raw, count),
        "development_frozen": route,
        "matched_reference_oracle": top_mask(gains, count),
    }.items():
        scores = np.where(mask, heavy, light)
        delta = scores - matched_random
        coverage = np.where(mask, heavy_returned, light_returned)
        results[name] = {"mean_segment_chrf_pp": float(scores.mean()), "escalation_fraction": float(mask.mean()),
                         "model_calls_per_input": 1.0 if name == "always_nllb" else 1 + float(mask.mean()),
                         "coverage": float(coverage.mean()),
                         "low_proxy_quality_all": float(np.mean(scores < QUALITY_BOUNDARY)),
                         "delta_vs_matched_random": float(delta.mean()),
                         "delta_95_document_bootstrap": paired_interval(rows, delta)}
    results["matched_random_expectation"] = {
        "mean_segment_chrf_pp": float(matched_random.mean()), "escalation_fraction": fraction,
        "model_calls_per_input": 1 + fraction, "coverage": expected_coverage_random,
    }
    risk_coverage = []
    sorted_indices = np.argsort(calibrated, kind="stable")
    for coverage in np.linspace(0.1, 1, 10):
        accepted = sorted_indices[:round(len(rows) * coverage)]
        risk_coverage.append({"coverage": len(accepted) / len(rows),
                              "observed_useful_escalation_rate_among_accepted": float(target[accepted].mean())})
    reliability = []
    for indices in np.array_split(sorted_indices, 10):
        reliability.append({"count": len(indices), "mean_probability": float(calibrated[indices].mean()),
                            "observed_fraction": float(target[indices].mean())})
    domains = {}
    for domain in sorted({row["domain"] for row in rows}):
        mask = np.asarray([row["domain"] == domain for row in rows])
        diff = np.where(route, heavy, light) - matched_random
        domains[domain] = {"examples": int(mask.sum()), "escalation_fraction": float(route[mask].mean()),
                           "policy_chrf_pp": float(np.where(route, heavy, light)[mask].mean()),
                           "delta_vs_global_matched_random": float(diff[mask].mean())}
    write_json(output / "routing-report.json", {
        "examples": len(rows), "excluded_development_overlap": int((~keep).sum()),
        "documents": len({r["group"] for r in rows}),
        "development_freeze_sha256": digest(freeze), "test_prediction_sha256": [digest(path) for path in files],
        "target": "NLLB improves on Marian by at least five segment chrF++ points",
        "positive_rate": float(target.mean()), "risk_coverage": risk_coverage, "policies": results,
        "reliability": reliability, "domain_slices": domains,
        "prediction": {"constant_development_prevalence": classification(
            target, np.full(len(rows), manifest["proxy_positive_counts"]["train"] / manifest["development_counts"]["train"])),
            "raw": classification(target, raw), "platt": classification(target, calibrated),
            "isotonic": classification(target, bundle["isotonic"].predict(raw))},
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("fit", "evaluate"))
    parser.add_argument("predictions", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    command = fit if args.stage == "fit" else evaluate
    command(args.predictions, args.output)


if __name__ == "__main__":
    main()
