"""Validate local prediction digests and publish FLORES-200 aggregates and figures."""
import argparse
import json
from pathlib import Path

from research.multilingual import summarize
from research.qe.data import digest, write_json


def make_figures(payload, directory):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    directory.mkdir(parents=True, exist_ok=True)
    palette = {"nllb": "#126f70", "marian-hi": "#bd622b"}

    def save(fig, name):
        fig.tight_layout()
        for suffix in ("png", "svg", "pdf"):
            fig.savefig(directory / f"{name}.{suffix}", dpi=240, bbox_inches="tight")
        plt.close(fig)

    models = payload["baselines"]
    directions = list(dict.fromkeys(result["direction"] for result in models))
    index = {direction: position for position, direction in enumerate(directions)}
    fig, axes = plt.subplots(1, 2, figsize=(12, 4), sharex=True)
    for axis, metric, label in zip(axes, ("bleu", "chrf_pp"), ("SacreBLEU", "chrF++"), strict=True):
        for model, color in palette.items():
            chosen = [row for row in models if row["alias"] == model]
            x = [index[row["direction"]] + (0.18 if model == "nllb" else -0.18) for row in chosen]
            axis.bar(x, [row["all"][metric] for row in chosen], width=0.34, label=model, color=color)
        axis.set_xticks(range(len(directions)), directions, rotation=45)
        axis.set_ylabel(label)
        axis.grid(axis="y", alpha=0.2)
    axes[0].legend(frameon=False)
    save(fig, "flores-language-quality")

    routing = payload.get("routing")
    if not routing:
        return
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    reliability = routing["reliability"]
    axes[0].plot([0, 1], [0, 1], color="#9b9b9b", linestyle="--")
    axes[0].plot([row["mean_probability"] for row in reliability],
                 [row["observed_fraction"] for row in reliability], color="#126f70", marker="o")
    axes[0].set(xlabel="Predicted useful escalation", ylabel="Observed fraction", xlim=(0, 1), ylim=(0, 1))
    coverage = routing["risk_coverage"]
    axes[1].plot([row["coverage"] for row in coverage],
                 [row["observed_useful_escalation_rate_among_accepted"] for row in coverage],
                 color="#126f70", marker="o")
    axes[1].set(xlabel="Coverage retained on Marian", ylabel="Useful escalation among retained", xlim=(0, 1), ylim=(0, 1))
    save(fig, "flores-calibration-selection")

    fig, axis = plt.subplots(figsize=(7, 4))
    keys = ["always_marian", "always_nllb", "matched_length", "matched_no_uncertainty", "development_frozen"]
    values = [routing["policies"][key] for key in keys]
    differences = [row["delta_vs_matched_random"] for row in values]
    interval = np.array([row["delta_95_document_bootstrap"] for row in values]).T
    # Draw interval endpoints directly. A percentile interval need not contain the point estimate.
    axis.hlines(range(len(keys)), interval[0], interval[1], color="#126f70")
    axis.scatter(differences, range(len(keys)), color="#126f70")
    axis.axvline(0, color="#9b9b9b", linestyle="--")
    axis.set_yticks(range(len(keys)), [name.replace("_", " ") for name in keys])
    axis.set_xlabel("Mean segment chrF++ difference vs. matched-rate random")
    save(fig, "flores-policy-intervals")


def publish(root, output, figures):
    baselines = []
    for directory in sorted(root.glob("*/devtest/*")):
        report_file = directory / "report.json"
        if not report_file.is_file():
            continue
        predictions = directory / "predictions.jsonl"
        report = json.loads(report_file.read_bytes())
        if digest(predictions) != report["predictions_sha256"]:
            raise ValueError(f"Prediction checksum mismatch in {directory}")
        rows = [json.loads(line) for line in predictions.read_bytes().splitlines()]
        for key, expected in summarize(rows).items():
            if report[key] != expected:
                raise ValueError(f"Recalculated {key} differs in {directory}")
        manifest = json.loads((directory / "manifest.json").read_bytes())
        baselines.append({"alias": directory.parent.parent.name, **manifest, **report,
                          "runtime": json.loads((directory / "runtime.json").read_bytes())})
        baselines[-1].pop("ids")
    if not baselines:
        raise ValueError("No completed devtest runs")
    payload = {"dataset": "FLORES-200 devtest", "baselines": baselines}
    path = root / "routing" / "routing-report.json"
    if path.is_file():
        payload["routing"] = json.loads(path.read_bytes())
        payload["routing_freeze"] = json.loads((path.parent / "freeze.json").read_bytes())
    write_json(output, payload)
    make_figures(payload, figures)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for positional in ("root", "output", "figures"):
        parser.add_argument(positional, type=Path)
    publish(**vars(parser.parse_args()))


if __name__ == "__main__":
    main()
