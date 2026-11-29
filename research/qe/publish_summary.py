"""Export aggregate-only dashboard data from an actual research run."""
import argparse
import json
from pathlib import Path

from .data import digest, write_json


def summarize(data, classical, output, report=None, fit=None, frozen_report=None, generation=None):
    def read(path):
        return json.loads(Path(path).read_text())

    dataset = read(Path(data) / "manifest.json")
    classical_fit = read(Path(classical) / "fit.json")
    if classical_fit["dataset_sha256"] != digest(Path(data) / "manifest.json"):
        raise ValueError("Classical fit and dataset do not match")
    results = {"dataset": {"scope": dataset["evidence"]["scope"],
                           "revision": dataset["evidence"].get("revision"),
                           "partitions": {key: item["rows"] for key, item in dataset["partitions"].items()}},
               "classical_validation": classical_fit["grid"], "validation_prevalence_ap": classical_fit["validation_prevalence_ap"],
               "comparison": None, "training": None, "ablations": None, "translation": None}
    if fit:
        fit_data = read(fit)
        if fit_data["config"]["dataset"] != classical_fit["dataset_sha256"]:
            raise ValueError("Neural fit and dataset do not match")
        results["training"] = {key: fit_data[key] for key in ("history", "peak_cuda_bytes", "session_seconds")}
    if report:
        value = read(report)
        if value["scope"] != results["dataset"]["scope"] or value["n"] != results["dataset"]["partitions"]["test"]:
            raise ValueError("Report scope or test count disagrees with dataset")
        results["comparison"] = {key: value[key] for key in ("n", "classical", "neural", "delta_ap", "paired_bootstrap")}
        results["ablations"] = {"uncalibrated_brier": value["neural_uncalibrated"]["brier"]}
        if frozen_report:
            frozen = read(frozen_report)
            if frozen["n"] != value["n"] or frozen["scope"] != value["scope"]:
                raise ValueError("Ablation report and comparison do not match")
            results["ablations"]["frozen_encoder_ap"] = frozen["neural"]["ap"]
    if generation:
        results["translation"] = read(generation)
    write_json(output, results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("data", "classical", "output"):
        parser.add_argument(option, type=Path)
    for option in ("report", "fit", "frozen-report", "generation"):
        parser.add_argument(f"--{option}", type=Path)
    summarize(**vars(parser.parse_args()))
