"""Offline policy replay on matched, human-rated translation candidates."""
from dataclasses import dataclass
from math import isfinite, log2


@dataclass(frozen=True)
class Candidate:
    poor: int
    risk: float
    cost: float
    latency_ms: float
    raw_risk: float | None = None

    def __post_init__(self):
        if self.poor not in (0, 1) or not 0 <= self.risk <= 1:
            raise ValueError("Require a binary human outcome and a valid score")
        if self.raw_risk is not None and not 0 <= self.raw_risk <= 1:
            raise ValueError("Raw risk must be a probability")
        if any(not isfinite(x) or x < 0 for x in (self.cost, self.latency_ms)):
            raise ValueError("Cost and latency must be finite and nonnegative")


def entropy(probability):
    return -sum(x * log2(x) for x in (probability, 1 - probability) if x)


def replay(pairs, threshold, stronger_prior, cost_weight=0, latency_weight=0,
           uncertainty_threshold=0.9, abstention_loss=0.5, *,
           expected_strong_cost=None, expected_strong_latency_ms=None, raw_threshold=None):
    """Use only initial risk and prespecified costs to decide whether to defer."""
    if not pairs:
        raise ValueError("Require matched candidates")
    if any(not 0 <= x <= 1 for x in (threshold, stronger_prior, uncertainty_threshold, abstention_loss)):
        raise ValueError("Invalid policy threshold")
    if any(not isfinite(x) or x < 0 for x in (cost_weight, latency_weight)):
        raise ValueError("Invalid policy weight")
    for weight, expected in ((cost_weight, expected_strong_cost), (latency_weight, expected_strong_latency_ms)):
        if (weight and expected is None) or (expected is not None and (not isfinite(expected) or expected < 0)):
            raise ValueError("Weighted routing requires a finite, prespecified fallback estimate")
    additional = cost_weight * (expected_strong_cost or 0) + latency_weight * (expected_strong_latency_ms or 0)
    policies = ["lightweight", "stronger", "calibrated", "entropy", "cost_sensitive"]
    if raw_threshold is not None:
        if not 0 <= raw_threshold <= 1 or any(c.raw_risk is None for pair in pairs for c in pair):
            raise ValueError("Raw routing requires a threshold and uncalibrated risks for both candidates")
        policies.append("uncalibrated")
    results = {}
    for policy in policies:
        errors = answered = deferred = abstained = 0
        cost = latency = 0.0
        for light, strong in pairs:
            escalated = (policy == "calibrated" and light.risk > threshold
                         or policy == "entropy" and (light.risk > threshold or entropy(light.risk) > uncertainty_threshold)
                         or policy == "cost_sensitive" and light.risk > stronger_prior + additional
                         or policy == "uncalibrated" and light.raw_risk > raw_threshold)
            candidate = strong if policy == "stronger" or escalated else light
            cost += candidate.cost + (light.cost if escalated else 0)
            latency += candidate.latency_ms + (light.latency_ms if escalated else 0)
            deferred += escalated
            rejects = (candidate.raw_risk > raw_threshold if policy == "uncalibrated"
                       else candidate.risk > threshold)
            if policy not in ("lightweight", "stronger") and rejects:
                abstained += 1
            else:
                errors += candidate.poor
                answered += 1
        n = len(pairs)
        results[policy] = {
            "loss": (errors + abstained * abstention_loss) / n,
            "coverage": answered / n, "risk": errors / answered if answered else None,
            "routing_rate": deferred / n, "abstention_rate": abstained / n,
            "mean_cost": cost / n, "mean_latency_ms": latency / n,
            "objective": (errors + abstained * abstention_loss + cost_weight * cost + latency_weight * latency) / n,
        }
    return results
