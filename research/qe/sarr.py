"""Numerical primitives for shift-aware reliability experiments."""
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, logit, rel_entr
from scipy.stats import beta

EPSILON = 1e-6
MIN_SEPARATION = 0.05


def probabilities(values):
    values = np.asarray(values, dtype=float)
    if not np.all(np.isfinite(values) & (values >= 0) & (values <= 1)):
        raise ValueError("Require finite probabilities in [0, 1]")
    return np.clip(values, EPSILON, 1 - EPSILON)


def prior_correct(scores, source, target):
    return expit(logit(probabilities(scores)) + logit(probabilities(target)) - logit(probabilities(source)))


def soft_bbse(source_scores, labels, target_scores):
    scores = probabilities(source_scores)
    target = probabilities(target_scores)
    labels = np.asarray(labels)
    if scores.shape != labels.shape or set(labels) != {0, 1} or not target.size:
        raise ValueError("Require both source classes and nonempty target scores")
    fpr = scores[labels == 0].mean()
    separation = scores[labels == 1].mean() - fpr
    if separation < MIN_SEPARATION:
        return None
    estimate = (target.mean() - fpr) / separation
    return float(estimate) if 0 < estimate < 1 else None


def em_prior(scores, source, max_steps=500):
    scores = probabilities(scores)
    if not scores.size or scores.std() < 0.01:
        return None
    prior = source
    for _ in range(max_steps):
        updated = float(prior_correct(scores, source, prior).mean())
        if abs(updated - prior) < 1e-5:
            return updated if 0.01 <= updated <= 0.99 else None
        prior = updated
    return None


def shift_distance(reference, candidate, bins=10):
    def histogram(scores):
        counts = np.histogram(probabilities(scores), bins=bins, range=(0, 1))[0] + 0.5
        return counts / counts.sum()

    a, b = histogram(reference), histogram(candidate)
    midpoint = (a + b) / 2
    return float((rel_entr(a, midpoint).sum() + rel_entr(b, midpoint).sum()) / 2)


def gate_features(classical, neural, shift=None):
    columns = [np.ones(len(classical)), classical, neural, abs(classical - neural)]
    if shift is not None:
        columns.append(shift)
    return np.column_stack(columns)


def blend(coefficients, features, classical, neural):
    weight = expit(features @ coefficients)
    return weight * classical + (1 - weight) * neural


def train_gate(features, classical, neural, labels):
    def loss(coefficients):
        score = probabilities(blend(coefficients, features, classical, neural))
        return float(-np.mean(labels * np.log(score) + (1 - labels) * np.log1p(-score))
                     + 0.01 * (coefficients[1:] @ coefficients[1:]))
    result = minimize(loss, np.zeros(features.shape[1]), method="L-BFGS-B")
    if not result.success:
        raise ValueError("Fusion optimizer failed")
    return result.x


def risk_threshold(scores, labels, budget, thresholds, alpha=0.05):
    """Choose among independently fixed thresholds with simultaneous binomial upper bounds."""
    scores, labels = np.asarray(scores), np.asarray(labels)
    if scores.shape != labels.shape or not set(labels).issubset({0, 1}):
        raise ValueError("Expected paired scores and binary outcomes")
    if not thresholds or not 0 < alpha < 1 or not 0 < budget < 1:
        raise ValueError("Require thresholds, a risk budget, and an error level")
    chosen = None
    for threshold in sorted(thresholds):
        accepted = labels[scores <= threshold]
        n = len(accepted)
        errors = int(accepted.sum())
        upper = beta.ppf(1 - alpha / len(thresholds), errors + 1, n - errors) if errors < n else 1
        if upper <= budget:
            chosen = {"threshold": threshold, "n": n, "upper_risk": float(upper)}
    return chosen


def selective(scores, labels, threshold):
    scores, labels = np.asarray(scores), np.asarray(labels)
    accepted = scores <= threshold if threshold is not None else np.zeros(len(scores), dtype=bool)
    return {"n": len(scores), "accepted": int(accepted.sum()), "coverage": float(accepted.mean()),
            "risk": float(labels[accepted].mean()) if accepted.any() else None}
