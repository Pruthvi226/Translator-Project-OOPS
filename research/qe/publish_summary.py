"""Export aggregate-only dashboard data from an actual research run."""
import argparse
import json
from pathlib import Path

from .data import digest, write_json


def summarize(data, classical, output, report=None, fit=None, frozen_report=None, generation=None,
              primary_freeze=None, ablation_freeze=None):
    def read(path):
        return json.loads(Path(path).read_bytes())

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
    def read_evaluation(path, freeze_path):
        value = read(path)
        if freeze_path is None or value["freeze_sha256"] != digest(freeze_path):
            raise ValueError("Evaluation must reference its original freeze record")
        hashes = read(freeze_path)["hashes"]
        if (hashes["dataset"] != classical_fit["dataset_sha256"]
                or hashes["classical_fit"] != digest(Path(classical) / "fit.json")
                or value["scope"] != results["dataset"]["scope"]
                or value["n"] != results["dataset"]["partitions"]["test"]):
            raise ValueError("Evaluation and the selected inputs do not match")
        return value

    if report:
        value = read_evaluation(report, primary_freeze)
        if fit is not None and read(primary_freeze)["hashes"]["neural_fit"] != digest(fit):
            raise ValueError("Neural fit and primary comparison do not match")
        results["comparison"] = {key: value[key] for key in
                                 ("n", "prevalence", "classical", "neural", "delta_ap", "paired_bootstrap")}
        results["ablations"] = {"uncalibrated_brier": value["neural_uncalibrated"]["brier"]}
        if frozen_report:
            frozen = read_evaluation(frozen_report, ablation_freeze)
            results["ablations"]["frozen_encoder_ap"] = frozen["neural"]["ap"]
    if generation:
        results["translation"] = read(generation)
    write_json(output, results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("data", "classical", "output"):
        parser.add_argument(option, type=Path)
    for option in ("report", "fit", "frozen-report", "generation", "primary-freeze", "ablation-freeze"):
        parser.add_argument(f"--{option}", type=Path)
    summarize(**vars(parser.parse_args()))
