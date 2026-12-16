"""Exploratory QE alternatives on the historical human-rated split."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix, hstack
from scipy.special import expit
from scipy.stats import pearsonr, spearmanr
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
from sklearn.preprocessing import StandardScaler

from backend.app.services.quality_features import features
from research.flores_routing import paired_interval
from research.qe.classical import calibrate, sparse_logits
from research.qe.data import digest, load_partition, write_json


def metrics(labels, probabilities):
    order = np.argsort(probabilities, kind="stable")
    accepted = np.cumsum(labels[order]) / np.arange(1, len(labels) + 1)
    bins = np.array_split(order, 10)
    return {"ap": float(average_precision_score(labels, probabilities)),
            "auc": float(roc_auc_score(labels, probabilities)), "brier": float(brier_score_loss(labels, probabilities)),
            "log_loss": float(log_loss(labels, probabilities)), "aurc": float(accepted.mean()),
            "ece_equal_count": float(sum(len(idx) * abs(labels[idx].mean() - probabilities[idx].mean())
                                         for idx in bins) / len(labels)),
            "coverage_risk": [{"coverage": k / len(labels), "risk": float(accepted[k-1])}
                              for k in [round(f * len(labels)) for f in (.1, .25, .5, .75, 1)]]}


def experiment(dataset, baseline, output):
    # Do not load the historical test split until all training and selection have finished.
    train, val, cal = (load_partition(dataset, role) for role in ("train", "validation", "calibration"))
    base = json.loads(baseline.read_bytes())
    words = [TfidfVectorizer(analyzer=mode, ngram_range=(2, 5) if mode == "char" else (1, 2),
                             max_features=30000, min_df=3).fit(getattr(row, field) for row in train)
             for field, mode in (("source", "char"), ("hypothesis", "char"), ("source", "word"), ("hypothesis", "word"))]
    fields = ("source", "hypothesis", "source", "hypothesis")
    scaler = StandardScaler().fit([features(r.source, r.hypothesis) for r in train])

    def transform(rows):
        structural = csr_matrix(scaler.transform([features(r.source, r.hypothesis) for r in rows]))
        return hstack([structural, *(v.transform(getattr(r, f) for r in rows)
                                      for f, v in zip(fields, words, strict=True))], format="csr")

    train_x, val_x = transform(train), transform(val)
    train_y = np.array([r.label for r in train])
    val_y = np.array([r.label for r in val])
    fits = {}
    validation = {"historical_char": float(average_precision_score(val_y, sparse_logits(base, val)))}
    for c in (.1, 1, 10):
        for balanced in (False, True):
            key = f"hybrid_{c}_{balanced}"
            model = LogisticRegression(C=c, class_weight="balanced" if balanced else None, max_iter=1000)
            model.fit(train_x, train_y)
            validation[key] = float(average_precision_score(val_y, model.decision_function(val_x)))
            fits[key] = model
    selected = max(validation, key=validation.get)
    new = max(fits, key=validation.get)
    cal_labels = np.array([r.label for r in cal])
    new_slope, new_offset = calibrate(fits[new].decision_function(transform(cal)), cal_labels)
    test = load_partition(dataset, "test")
    labels = np.asarray([row.label for row in test])
    probabilities = {"historical_char": expit(base["slope"] * sparse_logits(base, test) + base["offset"]),
                     new: expit(new_slope * fits[new].decision_function(transform(test)) + new_offset)}
    quality = np.array([r.score_std for r in test])
    reports = {}
    for name, values in probabilities.items():
        reports[name] = {**metrics(labels, values), "pearson_da": float(pearsonr(-values, quality).statistic),
                         "spearman_da": float(spearmanr(-values, quality).statistic)}
    compare = [{ "group": row.group or row.row_id} for row in test]
    # Paired interval on the largest coverage point that accepts half the historical cohort.
    accepted = {}
    for name, values in probabilities.items():
        mask = np.zeros(len(labels), dtype=float)
        mask[np.argsort(values, kind="stable")[:round(.5 * len(labels))]] = 1
        accepted[name] = labels * mask
    write_json(output, {"scope": "historical holdout exploratory comparison", "validation_ap": validation,
                       "selected_by_validation": selected, "best_new": new, "reports": reports,
                       "historical_coverage_test_n": len(test), "historical_coverage_prevalence": float(labels.mean()),
                       "paired_difference_in_accepted_low_rating_count_per_input_interval":
                           paired_interval(compare, accepted[new] - accepted["historical_char"]),
                       "baseline_sha256": digest(baseline), "dataset_manifest_sha256": digest(dataset / "manifest.json")})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=Path("research-data/indicqe-prepared"))
    parser.add_argument("--baseline", type=Path, default=Path("research-runs/rebuilt-classical/char_tfidf.json"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    experiment(args.dataset, args.baseline, args.out)


if __name__ == "__main__":
    main()
