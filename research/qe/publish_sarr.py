"""Validate aggregate SARR artifacts and export the CPU sandbox bundle."""
import argparse
import json
import math
from pathlib import Path

from .data import write_json


def validate(data, names, lower, upper):
    for name in names:
        value = data.get(name)
        if type(value) not in (float, int) or not math.isfinite(value) or not lower <= value <= upper:
            raise ValueError(f"Invalid aggregate metric: {name}")


def publish(experiment, routing, output):
    study, routes = [json.loads(path.read_bytes()) for path in (experiment, routing)]
    if study.get("schema") != 1 or study.get("scope") != "exploratory_development_only":
        raise ValueError("Expected a versioned development-only experiment")
    if routes.get("schema") != 1 or routes.get("scope") != "automatic_reference_metric_exploratory":
        raise ValueError("Expected an automatic-metric routing experiment")
    if study["classical_sha256"] != routes["qe_model_sha256"]:
        raise ValueError("The displayed runs must use the same base classical artifact")
    for scenario in study["controlled_prior_scenarios"].values():
        validate(scenario, ("alarm", "uncorrected_brier", "bbse_brier", "bbse_available"), 0, 1)
    for name in ("classical", "neural", "equal", "stack", "calibrated_gate"):
        validate(study["fusion"][name], ("ap", "brier"), 0, 1)
    for result in study["selective"].values():
        validate(result, ("coverage",), 0, 1)
        if result["accepted"]:
            validate(result, ("risk",), 0, 1)
        elif result["risk"] is not None or result["coverage"] != 0:
            raise ValueError("Zero coverage must have unavailable risk")
    for name, policy in routes["policies"].items():
        if policy["mean_chrf_pp"] is not None:
            validate(policy, ("mean_chrf_pp",), 0, 100)
        if name != "oracle_quality_ceiling":
            validate(policy, ("coverage",), 0, 1)
    write_json(output, {"experiment": study, "routing": routes})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("experiment", "routing", "output"):
        parser.add_argument(name, type=Path)
    publish(**vars(parser.parse_args()))
