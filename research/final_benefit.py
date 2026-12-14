"""Fit portable source-only and sequential incremental-benefit models."""
import argparse
import math
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import mean_absolute_error
from sklearn.preprocessing import StandardScaler

from backend.app.services.quality_features import features
from research.final_protocol import BUDGET, DIRECTIONS
from research.flores_routing import read_pairs, roles_for, top_mask
from research.qe.data import digest, write_json

SEEDS = (17, 29, 43)


def vector(direction, source, candidate=None):
    source_vector = [math.log1p(len(source)), math.log1p(len(source.split())),
                     sum(c.isdecimal() for c in source) / max(len(source), 1),
                     sum(not c.isascii() for c in source) / max(len(source), 1),
                     float(direction == "en-de")]
    if candidate is None:
        return source_vector
    structural = features(source, candidate)
    return source_vector + [value for i, value in enumerate(structural) if i != 9] + [float(not candidate)]


def score(model, inputs):
    x = np.asarray(inputs)
    return x @ np.asarray(model["weights"]).T + np.asarray(model["intercepts"])


def development_files(historical, new):
    return {pair: [root / alias / "dev" / pair / "predictions.jsonl" for alias in (f"marian-{pair[-2:]}", "nllb")]
            for pair, root in zip(DIRECTIONS, (historical, new), strict=True)}


def fit(historical, new, out):
    files = development_files(historical, new)
    cohorts = {pair: read_pairs(paths) for pair, paths in files.items()}
    rows = [{**row, "direction": pair} for pair, (items, *_) in cohorts.items() for row in items]
    # Link the same English source and article across target directions before splitting.
    roles = roles_for(rows)
    train, validation, calibration = (roles[k] for k in ("train", "validation", "calibration"))
    gain = np.concatenate([heavy - light for _, _, light, heavy in cohorts.values()])
    directions = np.asarray([row["direction"] for row in rows])
    clusters = np.asarray([row["group"] for row in rows])
    group_ids = np.unique(clusters[train])
    by_group = {group: np.flatnonzero(train & (clusters == group)) for group in group_ids}
    models = {}
    for stage in ("pre", "sequential", "length", "logistic"):
        uses_candidate = stage in {"sequential", "logistic"}
        x = np.asarray([vector(r["direction"], r["source"], r["hypothesis"] if uses_candidate else None) for r in rows])
        if stage == "length":
            x = x[:, :2]
        scaler = StandardScaler().fit(x[train])
        scaled = scaler.transform(x)
        weights, intercepts = [], []
        for seed in SEEDS if stage in {"pre", "sequential"} else (17,):
            rng = np.random.default_rng(seed)
            indices = (np.concatenate([by_group[group] for group in rng.choice(group_ids, len(group_ids))])
                       if stage in {"pre", "sequential"} else np.flatnonzero(train))
            estimator = LogisticRegression() if stage == "logistic" else Ridge(alpha=25)
            target = (gain[indices] >= 5).astype(int) if stage == "logistic" else gain[indices]
            estimator.fit(scaled[indices], target)
            weight = estimator.coef_.reshape(-1) / scaler.scale_
            weights.append(weight.tolist())
            intercepts.append(float(np.asarray(estimator.intercept_).item() - weight @ scaler.mean_))
        model = {"weights": weights, "intercepts": intercepts, "pairs": {}}
        predictions = score(model, x)
        mean, spread = predictions.mean(axis=1), predictions.std(axis=1)
        for pair in DIRECTIONS:
            cal = calibration & (directions == pair)
            val = validation & (directions == pair)
            residuals = np.abs(gain[cal] - mean[cal])
            rank = math.ceil((len(residuals) + 1) * .90)
            radius = float(np.sort(residuals)[rank - 1]) if rank <= len(residuals) else None
            settings = {"validation_mae": float(mean_absolute_error(gain[val], mean[val])) if stage != "logistic" else None,
                        "calibration_n": int(cal.sum()), "radius_90": radius, "variants": {}}
            for kappa in (-1, 0, 1) if stage in {"pre", "sequential"} else (0,):
                utility = mean + kappa * spread
                selected = top_mask(utility[val], math.floor(BUDGET * val.sum()))
                settings["variants"][str(kappa)] = {
                    "threshold": float(np.quantile(utility[cal], 1 - BUDGET)),
                    "validation_gain": float(np.mean(gain[val] * selected)),
                }
            settings["development_best_weight"] = max(settings["variants"],
                key=lambda k: (settings["variants"][k]["validation_gain"], k == "0"))
            model["pairs"][pair] = settings
        models[stage] = model
    out.parent.mkdir(parents=True, exist_ok=True)
    write_json(out, {"schema": 1, "method": "document-bootstrap ridge expected benefit",
                     "label": "segment chrF++ NLLB minus Marian",
                     "seeds": SEEDS, "training_predictions": {p: [digest(f) for f in paths] for p, paths in files.items()},
                     "role_counts": {p: {role: int((m & (directions == p)).sum()) for role, m in roles.items()}
                                     for p in DIRECTIONS}, "models": models})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--historical", type=Path, default=Path("research-runs/flores-main"))
    parser.add_argument("--new", type=Path, default=Path("research-runs/final/development"))
    parser.add_argument("--out", type=Path, default=Path("research-runs/final/benefit.json"))
    args = parser.parse_args()
    fit(args.historical, args.new, args.out)


if __name__ == "__main__":
    main()
