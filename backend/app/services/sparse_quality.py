"""CPU inference for the pinned character TF–IDF export."""
import math
import re
from collections import Counter

from .quality_features import FEATURE_COUNT, features


def finite_vector(value, size):
    if (not isinstance(value, list) or len(value) != size
            or any(type(x) not in (float, int) or not math.isfinite(x) or abs(x) > 1e6 for x in value)):
        raise ValueError("Invalid numeric vector")


def validate(artifact):
    for key in ("scale", "mean"):
        finite_vector(artifact[key], FEATURE_COUNT)
    if min(artifact["scale"]) <= 0:
        raise ValueError("Invalid structural scales")
    size = FEATURE_COUNT
    for field in ("source", "hypothesis"):
        spec = artifact["text"][field]
        vocabulary = spec["vocabulary"]
        if (not isinstance(vocabulary, dict) or not 1 <= len(vocabulary) <= 20_000
                or any(not 3 <= len(term) <= 5 or type(index) is not int for term, index in vocabulary.items())
                or set(vocabulary.values()) != set(range(len(vocabulary)))):
            raise ValueError("Invalid TF–IDF vocabulary")
        finite_vector(spec["idf"], len(vocabulary))
        if min(spec["idf"]) <= 0:
            raise ValueError("Invalid IDF")
        size += len(vocabulary)
    finite_vector(artifact["weights"], size)
    finite_vector([artifact["intercept"]], 1)
    return artifact


def logit(artifact, source, candidate):
    weights = artifact["weights"]
    raw = artifact["intercept"] + sum(
        weights[i] * (value - artifact["mean"][i]) / artifact["scale"][i]
        for i, value in enumerate(features(source, candidate))
    )
    offset = FEATURE_COUNT
    for field, text in (("source", source), ("hypothesis", candidate)):
        spec = artifact["text"][field]
        vocabulary = spec["vocabulary"]
        text = re.sub(r"\s\s+", " ", text.lower())
        counts = Counter(vocabulary[term] for n in range(3, 6) for i in range(len(text) - n + 1)
                         if (term := text[i:i + n]) in vocabulary)
        weighted = {i: count * spec["idf"][i] for i, count in counts.items()}
        norm = math.sqrt(sum(value * value for value in weighted.values()))
        if norm:
            raw += sum(weights[offset + i] * value for i, value in weighted.items()) / norm
        offset += len(vocabulary)
    return raw
