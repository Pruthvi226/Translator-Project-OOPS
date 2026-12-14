"""Fail-closed adaptive translation promotion policy."""
import math

POLICY_VERSION = "external-wmt24-v1"
REQUIREMENTS = {
    "quality_lower_ci": ("ge", -2.0),
    "heavy_call_reduction": ("ge", .25),
    "p95_ms_ratio": ("le", 1.05),
    "accepted_low_rating_fraction": ("le", .20),
    "total_compute_ratio": ("le", .80),
    "binary": (
        "human_evaluation", "per_language_validation", "concurrent_inference", "failure_recovery",
        "restoration", "security_checks", "integration_checks", "production_license",
        "representative_monitoring", "rollback", "independent_evaluation",
    ),
}


def assessment(evidence):
    """Require one explicitly provenance-verified value per policy gate."""
    gates = {}
    for key, spec in REQUIREMENTS.items():
        if key == "binary":
            for flag in spec:
                entry = evidence.get(flag)
                gates[flag] = "pass" if entry is True else "fail" if entry is False else "missing"
            continue
        value = evidence.get(key)
        if type(value) not in (int, float) or not math.isfinite(value):
            gates[key] = "missing"
            continue
        operator, threshold = spec
        qualified = value >= threshold if operator == "ge" else value <= threshold
        gates[key] = "pass" if qualified else "fail"
    return {"policy_version": POLICY_VERSION, "eligible": all(result == "pass" for result in gates.values()),
            "gates": gates}
