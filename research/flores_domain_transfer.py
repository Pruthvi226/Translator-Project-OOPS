"""Leave one FLORES domain out of supervised training and calibration."""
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
    development_files = paths(root, "dev")
    development, features, light, heavy = read_pairs(development_files)
    roles = roles_for(development)
    labels = heavy - light >= GAIN_BOUNDARY
    dev_domains = np.asarray([row["domain"] for row in development])
    domains = sorted(set(dev_domains))
    frozen = {}
    for domain in domains:
        train = roles["train"] & (dev_domains != domain)
        calibration = roles["calibration"] & (dev_domains != domain)
        base = make_pipeline(StandardScaler(), LogisticRegression()).fit(features[train], labels[train])
        raw = base.predict_proba(features[calibration])[:, 1]
        platt = LogisticRegression().fit(logit(raw), labels[calibration])
        calibrated = platt.predict_proba(logit(raw))[:, 1]
        cutoff = float(np.quantile(calibrated, 1 - ESCALATION))
        frozen[domain] = (base, platt, cutoff, int(train.sum()), int(calibration.sum()))

    test_files = paths(root, "devtest")
    rows, features, light, heavy = read_pairs(test_files)
    dev_sources = {canonical(row["source"]) for row in development}
    dev_groups = {row["group"] for row in development}
    eligible = np.asarray([canonical(row["source"]) not in dev_sources and row["group"] not in dev_groups for row in rows])
    test_domains = np.asarray([row["domain"] for row in rows])
    reports = {}
    for domain, (base, platt, cutoff, n_train, n_calibration) in frozen.items():
        held_out = eligible & (test_domains == domain)
        domain_rows = [row for row, keep in zip(rows, held_out, strict=True) if keep]
        raw = base.predict_proba(features[held_out])[:, 1]
        calibrated = platt.predict_proba(logit(raw))[:, 1]
        gain = (heavy - light)[held_out]
        route = calibrated >= cutoff
        diff = (route.astype(float) - route.mean()) * gain
        reports[domain] = {"training_examples": n_train, "calibration_examples": n_calibration,
                           "test_examples": len(domain_rows), "cutoff": cutoff,
                           "useful_escalation_prevalence": float((gain >= GAIN_BOUNDARY).mean()),
                           "metrics": classification(gain >= GAIN_BOUNDARY, calibrated),
                           "escalation_fraction": float(route.mean()), "delta_vs_matched_random": float(diff.mean()),
                           "delta_95_document_bootstrap": paired_interval(domain_rows, diff)}
    write_json(output, {"scope": "exploratory leave-domain-out within FLORES-200", "domains": reports,
                        "development_sha256": [digest(path) for path in development_files],
                        "devtest_sha256": [digest(path) for path in test_files],
                        "implementation_sha256": digest(Path(__file__)),
                        "primary_freeze_sha256": digest(root / "routing" / "freeze.json")})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    evaluate(args.predictions, args.output)


if __name__ == "__main__":
    main()
