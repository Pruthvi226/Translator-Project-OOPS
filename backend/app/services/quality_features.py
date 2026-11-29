"""Deterministic En–Hi quality features shared by fitting and CPU scoring."""
import math
import re
import unicodedata
from collections import Counter

FEATURE_COUNT = 12


def numbers(text):
    digits = "".join(str(unicodedata.decimal(c)) if c.isdecimal() else " " for c in text)
    return Counter(re.findall(r"[0-9]+", digits))


def features(source, candidate):
    src_chars, tgt_chars = len(source), len(candidate)
    src_tokens, tgt_tokens = len(source.split()), len(candidate.split())
    tgt_letters = [c for c in candidate if c.isalpha()]
    return [
        math.log1p(src_chars), math.log1p(tgt_chars),
        math.log1p(src_tokens), math.log1p(tgt_tokens),
        abs(math.log((src_chars + 1) / (tgt_chars + 1))),
        abs(math.log((src_tokens + 1) / (tgt_tokens + 1))),
        sum(c.isdecimal() for c in source) / max(src_chars, 1),
        sum(c.isdecimal() for c in candidate) / max(tgt_chars, 1),
        float(numbers(source) != numbers(candidate)),
        sum("DEVANAGARI" in unicodedata.name(c, "") for c in tgt_letters) / max(len(tgt_letters), 1),
        float(" ".join(source.casefold().split()) == " ".join(candidate.casefold().split())),
        sum(unicodedata.category(c).startswith("P") for c in candidate) / max(tgt_chars, 1),
    ]


def sigmoid(value):
    if value >= 0:
        return 1 / (1 + math.exp(-value))
    odds = math.exp(value)
    return odds / (1 + odds)


def score(artifact, source, candidate):
    logit = artifact["intercept"] + sum(
        weight * x for weight, x in zip(artifact["weights"], features(source, candidate), strict=True)
    )
    return sigmoid(artifact["slope"] * logit + artifact["offset"])
