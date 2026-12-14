"""Score the locked benchmark and construct matched-call replay frontiers."""
import argparse
import json
import math
from pathlib import Path

import joblib
import numpy as np
from sacrebleu.metrics import BLEU, CHRF
from sklearn.metrics import mean_absolute_error, roc_auc_score

from backend.app.services.quality_features import features
from research.final_benefit import score, vector
from research.final_protocol import DIRECTIONS, GRID, MARGIN
from research.flores_routing import calibrate, paired_interval, probabilities, top_mask
from research.qe.data import digest, write_json


def outputs(run, pair, alias):
    path = run / pair / alias / "predictions.json"
    transaction = json.loads((path.parent / "report.json").read_bytes())
    if transaction["prediction_sha256"] != digest(path):
        raise ValueError("Prediction checksum differs from the generation report")
    return json.loads(path.read_bytes()), digest(path)


def scores_and_labels(rows):
    metric = CHRF(word_order=2)
    return np.asarray([metric.sentence_score(r["hypothesis"], [r["reference"]]).score
                       if r["hypothesis"] else 0. for r in rows])


def primary(rows, light, heavy, mask):
    gain = heavy - light
    selected = np.where(mask, heavy, light)
    difference = selected - heavy
    low, high = paired_interval(rows, difference)
    return {"heavy_calls": int(mask.sum()), "heavy_fraction": float(mask.mean()),
            "mean_segment_chrf_pp": float(selected.mean()), "delta_to_heavy": float(difference.mean()),
            "interval_95": [low, high], "proxy_non_inferior": bool(low > -MARGIN),
            "below_40_segment_chrf_pp": float(np.mean(selected < 40)),
            "delta_vs_equal_count_random": float(np.mean((mask.astype(float) - mask.mean()) * gain))}


def evaluate(args):
    policy = json.loads(args.policy.read_bytes())
    data_manifest = json.loads((args.dataset / "dataset.json").read_bytes())
    protocol_sha = digest(args.protocol)
    lock = json.loads(args.freeze.read_bytes())
    if (lock["policy_sha256"] != digest(args.policy) or lock["dataset_sha256"] != digest(args.dataset / "dataset.json")
            or lock["protocol_sha256"] != protocol_sha):
        raise ValueError("External evaluation freeze differs from the current protocol, policy, or dataset")
    older = json.loads((args.historical / "freeze.json").read_bytes())
    checkpoint = args.historical / "routing.joblib"
    if digest(checkpoint) != older["artifact_sha256"]:
        raise ValueError("Historical logistic checkpoint checksum mismatch")
    prior = joblib.load(checkpoint)
    results = {}
    selected_rows = {}
    for pair in DIRECTIONS:
        light_rows, light_hash = outputs(args.run, pair, f"marian-{pair[-2:]}")
        heavy_rows, heavy_hash = outputs(args.run, pair, "nllb")
        source_file = args.dataset / f"{pair}.json"
        if digest(source_file) != data_manifest["directions"][pair]["sha256"]:
            raise ValueError("External dataset source hash changed")
        expected = json.loads(source_file.read_bytes())
        for reference, light, heavy in zip(expected, light_rows, heavy_rows, strict=True):
            if any(reference[key] != light[key] or reference[key] != heavy[key]
                   for key in ("id", "source", "reference", "group", "domain")):
                raise ValueError("Baseline predictions are misaligned")
        lq, hq = scores_and_labels(light_rows), scores_and_labels(heavy_rows)
        gains = hq - lq
        ordering = {}
        frozen = {}
        diagnostics = {}
        for name, model in policy["models"].items():
            x = [vector(pair, row["source"], row["hypothesis"] if name in {"sequential", "logistic"} else None)
                 for row in light_rows]
            if name == "length":
                x = [r[:2] for r in x]
            predicted = score(model, x)
            mean, spread = predicted.mean(axis=1), predicted.std(axis=1)
            parameters = model["pairs"][pair]
            for weight, params in parameters["variants"].items():
                label = name if weight == "0" else f"{name}_spread_{weight}"
                utility = mean + float(weight) * spread
                ordering[label] = utility
                frozen[label] = utility >= params["threshold"]
            gain_label = gains >= 5
            if name != "logistic":
                radius = parameters["radius_90"]
                diagnostics[name] = {"mae": float(mean_absolute_error(gains, mean)),
                                     "auc_gain_at_least_5": float(roc_auc_score(gain_label, mean)),
                                     "mean_spread": float(spread.mean()),
                                     "covered_by_dev_90_interval": float(np.mean(np.abs(gains - mean) <= radius))
                                     if radius is not None else None, "interval_width": 2 * radius
                                     if radius is not None else None}
        if pair == "en-hi":
            x = np.asarray([features(row["source"], row["hypothesis"]) for row in light_rows])[:, prior["columns"]]
            probabilities_by_seed = probabilities(prior["models"], x)
            ordering["prior_logistic"] = (calibrate(prior, probabilities_by_seed.mean(axis=0))
                                           + prior["gamma"] * probabilities_by_seed.std(axis=0))
            frozen["prior_logistic"] = ordering["prior_logistic"] >= prior["cutoff"]
        frontiers = []
        for f in GRID:
            k = int(math.floor(f * len(gains)))
            rate = k / len(gains)
            choices = {key: float(lq.mean() + np.mean(gains * top_mask(s, k))) for key, s in ordering.items()}
            choices["matched_oracle"] = float(lq.mean() + np.mean(gains * top_mask(gains, k)))
            choices["matched_random"] = float(lq.mean() + rate * gains.mean())
            frontiers.append({"fraction": rate, "heavy_calls": k, "scores": choices})
        fixed = {name: primary(expected, lq, hq, mask) for name, mask in frozen.items()}
        fixed["always_light"] = primary(expected, lq, hq, np.zeros(len(gains), dtype=bool))
        fixed["always_heavy"] = primary(expected, lq, hq, np.ones(len(gains), dtype=bool))
        selected_rows[pair] = {name: [heavy["hypothesis"] if active else light["hypothesis"]
                                      for light, heavy, active in zip(light_rows, heavy_rows, mask, strict=True)]
                                for name, mask in frozen.items()}
        base = {}
        reference = [[r["reference"] for r in expected]]
        for alias, rows in (("marian", light_rows), ("nllb", heavy_rows)):
            metrics = (BLEU(), CHRF(word_order=2))
            quality = [metric.corpus_score([r["hypothesis"] for r in rows], reference).score for metric in metrics]
            base[alias] = {"bleu": quality[0], "chrf_pp": quality[1], "signatures": [str(m.get_signature()) for m in metrics],
                           "failures": sum(not r["hypothesis"] for r in rows)}
        results[pair] = {"examples": len(gains), "documents": len({r["group"] for r in expected}),
                         "beneficial_prevalence": float(np.mean(gains >= 5)), "policy_prediction": diagnostics,
                         "baseline": base, "frozen": fixed, "frontier": frontiers,
                         "prediction_sha256": [light_hash, heavy_hash],
                         "minimum_exact_oracle_heavy_fraction_within_margin": min(
                             (p["fraction"] for p in frontiers if p["scores"]["matched_oracle"] >= hq.mean() - MARGIN),
                             default=None)}
    write_json(args.run / "routed-predictions.json", selected_rows)
    write_json(args.out, {"evaluation_freeze_sha256": digest(args.freeze), "protocol_sha256": protocol_sha,
                          "policy_sha256": digest(args.policy), "dataset_sha256": digest(args.dataset / "dataset.json"),
                          "proxy_margin": MARGIN, "directions": results})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=Path("research-data/final-wmt24"))
    parser.add_argument("--run", type=Path, default=Path("research-runs/final/external"))
    parser.add_argument("--historical", type=Path, default=Path("research-runs/flores-main/routing"))
    parser.add_argument("--policy", type=Path, default=Path("research-runs/final/benefit.json"))
    parser.add_argument("--protocol", type=Path, default=Path("docs/research/final/CONFIRMATORY_PROTOCOL.md"))
    parser.add_argument("--freeze", type=Path, default=Path("research-runs/final/evaluation-freeze.json"))
    parser.add_argument("--out", type=Path, required=True)
    evaluate(parser.parse_args())


if __name__ == "__main__":
    main()
