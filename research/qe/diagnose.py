"""Fit shortcut controls on training data and report on validation only."""
import argparse
from pathlib import Path

import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.preprocessing import StandardScaler

from backend.app.services.quality_features import features

from .data import digest, load_partition, write_json


def diagnose(data, output):
    names = ("train", "validation", "calibration")
    rows = {name: load_partition(data, name) for name in names}
    stats = {}
    for name, partition in rows.items():
        stats[name] = {"n": len(partition), "prevalence": float(np.mean([row.label for row in partition])),
                       "da_quantiles": np.quantile([row.score_std for row in partition], [.1, .5, .9]).tolist(),
                       "source_words": np.quantile([len(row.source.split()) for row in partition], [.1, .5, .9]).tolist(),
                       "candidate_words": np.quantile([len(row.hypothesis.split()) for row in partition], [.1, .5, .9]).tolist(),
                       "with_provider_id": sum(bool(row.system_id) for row in partition)}
    train, valid = rows["train"], rows["validation"]
    y_train, y_valid = [[row.label for row in partition] for partition in (train, valid)]
    text = {}
    for field in ("source", "hypothesis"):
        vectorizer = TfidfVectorizer(analyzer="char", ngram_range=(3, 5), min_df=2, max_features=20_000)
        text[field] = [vectorizer.fit_transform(getattr(row, field) for row in train),
                       vectorizer.transform(getattr(row, field) for row in valid)]
    rng = np.random.default_rng(17)
    matrices = {
        **text,
        "shuffled_source": [hstack([source[rng.permutation(source.shape[0])], target])
                            for source, target in zip(text["source"], text["hypothesis"])],
        "paired": [hstack(pair) for pair in zip(text["source"], text["hypothesis"])],
        "length": [[[len(row.source.split()), len(row.hypothesis.split())] for row in partition]
                   for partition in (train, valid)],
        "structural": [[features(row.source, row.hypothesis) for row in partition] for partition in (train, valid)],
    }
    report = {"prevalence": float(np.mean(y_valid))}
    for name, (development, validation) in matrices.items():
        if name in ("length", "structural"):
            scaler = StandardScaler().fit(development)
            development, validation = scaler.transform(development), scaler.transform(validation)
        model = LogisticRegression(C=1, max_iter=2000).fit(development, y_train)
        report[name] = float(average_precision_score(y_valid, model.decision_function(validation)))
    write_json(output, {"dataset_sha256": digest(data / "manifest.json"), "scope": "validation_only",
                        "partitions": stats, "validation_ap": report})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("output", type=Path)
    diagnose(**vars(parser.parse_args()))
