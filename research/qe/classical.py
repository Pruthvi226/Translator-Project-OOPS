"""Train calibrated structural models and select classical baselines on validation AP."""
import json
import subprocess
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.sparse import csr_matrix, hstack
from scipy.special import expit
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.preprocessing import StandardScaler

from backend.app.services.quality_features import features, score

from .data import digest, load_partition, write_json


def calibrate(logits, labels):
    def objective(params):
        slope, offset = params
        z = slope * logits + offset
        return np.mean(np.logaddexp(0, z) - labels * z)
    fit = minimize(objective, [1.0, 0.0], bounds=[(1e-4, 100), (-50, 50)])
    if not fit.success:
        raise ValueError(f"Calibration failed: {fit.message}")
    return fit.x.tolist()


def train_classical(data, output):
    data, output = Path(data), Path(output)
    train, valid, calibration = [
        load_partition(data, name) for name in ("train", "validation", "calibration")
    ]
    labels = np.array([row.label for row in train])
    val_labels = [row.label for row in valid]
    vectors = {name: np.array([features(row.source, row.hypothesis) for row in records])
               for name, records in (("train", train), ("validation", valid), ("calibration", calibration))}
    scaler = StandardScaler().fit(vectors["train"])
    scaled = {name: scaler.transform(values) for name, values in vectors.items()}
    sparse = {name: [csr_matrix(values)] for name, values in scaled.items()}
    text_transforms = {}
    for column in ("source", "hypothesis"):
        tfidf = TfidfVectorizer(analyzer="char", ngram_range=(3, 5), min_df=2, max_features=20_000)
        tfidf.fit(getattr(row, column) for row in train)
        text_transforms[column] = {
            "vocabulary": {term: int(index) for term, index in tfidf.vocabulary_.items()},
            "idf": tfidf.idf_.tolist(),
        }
        for name, records in (("train", train), ("validation", valid), ("calibration", calibration)):
            sparse[name].append(tfidf.transform(getattr(row, column) for row in records))
    sparse = {name: hstack(values, format="csr") for name, values in sparse.items()}
    output.mkdir(parents=True, exist_ok=False)
    grid, winners = [], {}
    for name, values in (("structural", scaled), ("char_tfidf", sparse)):
        best = None
        for c in (0.1, 1, 10):
            model = LogisticRegression(C=c, max_iter=2000).fit(values["train"], labels)
            ap = float(average_precision_score(val_labels, model.decision_function(values["validation"])))
            grid.append({"model": name, "C": c, "validation_ap": ap})
            if best is None or ap > best[0]:
                best = ap, model
        winners[name] = best

    model = winners["structural"][1]
    logits = model.decision_function(scaled["calibration"])
    slope, offset = calibrate(logits, np.array([row.label for row in calibration]))
    weights = model.coef_[0] / scaler.scale_
    threshold = float(np.quantile(expit(slope * logits + offset), 0.8, method="higher"))
    manifest = json.loads((data / "manifest.json").read_bytes())
    artifact = {"schema": 1, "direction": "en-hi", "scope": manifest["evidence"]["scope"],
                "weights": weights.tolist(), "intercept": float(model.intercept_[0] - weights @ scaler.mean_),
                "slope": slope, "offset": offset, "threshold": threshold}
    if not np.allclose([score(artifact, row.source, row.hypothesis) for row in calibration],
                       expit(slope * logits + offset), atol=1e-12, rtol=1e-12):
        raise ValueError("CPU artifact parity check failed")
    artifact_path = output / "structural.json"
    write_json(artifact_path, artifact)
    char_model = winners["char_tfidf"][1]
    char_logits = char_model.decision_function(sparse["calibration"])
    char_slope, char_offset = calibrate(char_logits, np.array([row.label for row in calibration]))
    sparse_path = output / "char_tfidf.json"
    sparse_artifact = {
        "scale": scaler.scale_.tolist(), "mean": scaler.mean_.tolist(), "text": text_transforms,
        "weights": char_model.coef_[0].tolist(), "intercept": float(char_model.intercept_[0]),
        "slope": char_slope, "offset": char_offset,
        "threshold": float(np.quantile(expit(char_slope * char_logits + char_offset), 0.8, method="higher")),
    }
    if not np.allclose(score_sparse(sparse_artifact, calibration),
                       expit(char_slope * char_logits + char_offset), atol=1e-12, rtol=1e-12):
        raise ValueError("Sparse artifact parity check failed")
    write_json(sparse_path, sparse_artifact)
    write_json(output / "fit.json", {
        "dataset_sha256": digest(data / "manifest.json"),
        "structural_sha256": digest(artifact_path),
        "char_tfidf_sha256": digest(sparse_path),
        "git_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "grid": grid, "validation_prevalence_ap": float(np.mean(val_labels)),
        "selected_classical": max(winners, key=lambda name: winners[name][0]),
        "serving_export": "structural",
    })


def sparse_logits(artifact, rows):
    inputs = np.array([features(r.source, r.hypothesis) for r in rows])
    chunks = [csr_matrix((inputs - artifact["mean"]) / artifact["scale"])]
    for field in ("source", "hypothesis"):
        saved = artifact["text"][field]
        vectorizer = TfidfVectorizer(analyzer="char", ngram_range=(3, 5), vocabulary=saved["vocabulary"])
        vectorizer.idf_ = np.array(saved["idf"])
        chunks.append(vectorizer.transform(getattr(row, field) for row in rows))
    return hstack(chunks, format="csr") @ artifact["weights"] + artifact["intercept"]


def score_sparse(artifact, rows):
    return expit(artifact["slope"] * sparse_logits(artifact, rows) + artifact["offset"])
