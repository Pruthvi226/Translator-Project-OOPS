"""Offline policy replay on matched, human-rated translation candidates."""
from dataclasses import dataclass
from math import isfinite, log2


@dataclass(frozen=True)
class Candidate:
    poor: int
    risk: float
    cost: float
    latency_ms: float

    def __post_init__(self):
        if self.poor not in (0, 1) or not 0 <= self.risk <= 1:
            raise ValueError("Require a binary human outcome and a valid score")
        if any(not isfinite(x) or x < 0 for x in (self.cost, self.latency_ms)):
            raise ValueError("Cost and latency must be finite and nonnegative")


def entropy(probability):
    return -sum(x * log2(x) for x in (probability, 1 - probability) if x)


def replay(pairs, threshold, stronger_prior, cost_weight=0, latency_weight=0,
           uncertainty_threshold=0.9, abstention_loss=0.5):
    """Use only initial risk and prespecified costs to decide whether to defer."""
    if not pairs:
        raise ValueError("Require matched candidates")
    if any(not 0 <= x <= 1 for x in (threshold, stronger_prior, uncertainty_threshold, abstention_loss)):
        raise ValueError("Invalid policy threshold")
    if any(not isfinite(x) or x < 0 for x in (cost_weight, latency_weight)):
        raise ValueError("Invalid policy weight")
    results = {}
    for policy in ("lightweight", "stronger", "calibrated", "entropy", "cost_sensitive"):
        errors = answered = deferred = abstained = 0
        cost = latency = 0.0
        for light, strong in pairs:
            additional = cost_weight * strong.cost + latency_weight * strong.latency_ms
            escalated = (policy == "calibrated" and light.risk > threshold
                         or policy == "entropy" and (light.risk > threshold or entropy(light.risk) > uncertainty_threshold)
                         or policy == "cost_sensitive" and light.risk > stronger_prior + additional)
            candidate = strong if policy == "stronger" or escalated else light
            cost += candidate.cost + (light.cost if escalated else 0)
            latency += candidate.latency_ms + (light.latency_ms if escalated else 0)
            deferred += escalated
            if policy not in ("lightweight", "stronger") and candidate.risk > threshold:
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
