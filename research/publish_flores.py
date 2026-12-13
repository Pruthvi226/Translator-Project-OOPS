"""Validate local prediction digests and publish FLORES-200 aggregates and figures."""
import argparse
import json
from pathlib import Path

from research.multilingual import DIRECTIONS, summarize
from research.qe.data import digest, write_json


def make_figures(payload, directory):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    directory.mkdir(parents=True, exist_ok=True)
    palette = {"nllb": "#126f70", "marian-hi": "#bd622b", "marian-de": "#a56740"}

    def save(fig, name):
        fig.tight_layout()
        for suffix in ("png", "svg", "pdf"):
            path = directory / f"{name}.{suffix}"
            fig.savefig(path, dpi=240, bbox_inches="tight")
            if suffix == "svg":
                svg = path.read_text(encoding="utf-8")
                path.write_text("\n".join(line.rstrip() for line in svg.splitlines()) + "\n",
                                encoding="utf-8", newline="\n")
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

    hindi = [row for row in models if row["direction"] == "en-hi" and row["device"] == "cuda"]
    if hindi:
        fig, axes = plt.subplots(1, 2, figsize=(8, 3.7))
        names = [row["alias"] for row in hindi]
        axes[0].bar(names, [row["warm_examples_per_second"] for row in hindi], color=[palette[name] for name in names])
        axes[0].set_ylabel("Warm examples/s")
        axes[1].bar(names, [max(session["peak_cuda_allocated_bytes"] for session in row["runtime"]["sessions"])
                            / 2**30 for row in hindi], color=[palette[name] for name in names])
        axes[1].set_ylabel("Peak allocated CUDA memory (GiB)")
        save(fig, "flores-hindi-gpu-profile")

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

    fig, axis = plt.subplots(figsize=(7, 4))
    chart_policies = {"always_marian": "Marian", "always_nllb": "NLLB", "development_frozen": "Frozen cascade",
                      "matched_random_expectation": "Random (expected)", "matched_reference_oracle": "Oracle"}
    for key, label in chart_policies.items():
        policy = routing["policies"][key]
        x, y = policy["escalation_fraction"], policy["mean_segment_chrf_pp"]
        axis.scatter(x, y, color="#126f70" if key == "development_frozen" else "#5d6470")
        axis.annotate(label, (x, y), xytext=(5, 4), textcoords="offset points")
    axis.set(xlabel="Fraction of inputs evaluated by NLLB", ylabel="Mean segment chrF++", xlim=(-0.05, 1.16))
    axis.grid(alpha=0.2)
    save(fig, "flores-quality-heavy-use")

    if "domain_transfer" in payload:
        domains = payload["domain_transfer"]["domains"]
        fig, axis = plt.subplots(figsize=(6, 3.5))
        for index, row in enumerate(domains.values()):
            low, high = row["delta_95_document_bootstrap"]
            axis.hlines(index, low, high, color="#126f70")
            axis.scatter(row["delta_vs_matched_random"], index, color="#126f70")
        axis.axvline(0, color="#9b9b9b", linestyle="--")
        axis.set_yticks(range(len(domains)), list(domains))
        axis.set_xlabel("chrF++ gain vs. matched-rate random")
        save(fig, "flores-domain-transfer")

    if "language_transfer" in payload:
        transfer = payload["language_transfer"]
        fig, axes = plt.subplots(1, 2, figsize=(8, 3.7))
        axes[0].bar(["Hindi training", "German test"],
                    [transfer["useful_escalation_training_prevalence"], transfer["useful_escalation_test_prevalence"]],
                    color="#126f70")
        axes[0].set(ylabel="Useful escalation rate", ylim=(0, 1))
        axes[1].bar(["Marian", "Cascade", "NLLB"],
                    [transfer[f"{name}_mean_chrf_pp"] for name in ("marian", "cascade", "nllb")],
                    color="#bd622b")
        axes[1].set_ylabel("German test segment chrF++")
        save(fig, "flores-language-transfer")

    if "live" in payload:
        fig, axis = plt.subplots(figsize=(6, 4))
        for label, row in payload["live"]["policies"].items():
            point = (row["p50_p95_ms"][1], row["mean_chrf_pp"])
            axis.scatter(*point, color="#126f70")
            axis.annotate(label.replace("_", " "), point, xytext=(5, 4), textcoords="offset points")
        axis.margins(x=0.25, y=0.2)
        axis.set(xlabel="Warm local request p95 (ms)", ylabel="Mean segment chrF++")
        save(fig, "flores-live-latency")

    if "adaptation" in payload:
        history = payload["adaptation"]["freeze"]["history"]
        fig, axis = plt.subplots(figsize=(6, 4))
        epochs = [row["epoch"] for row in history]
        for role, color in (("training", "#126f70"), ("validation", "#bd622b")):
            axis.plot(epochs, [row[f"{role}_loss"] for row in history], "o-", color=color, label=role)
        axis.set(xticks=epochs, xlabel="Epoch", ylabel="Mean token loss")
        axis.legend(frameon=False)
        save(fig, "flores-marian-adaptation")


def publish(root, output, figures, browser=None, domain_transfer=None, language_transfer=None,
            live=None, adaptation=None):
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
    baselines.sort(key=lambda row: (DIRECTIONS.index(row["direction"]), row["alias"]))
    payload = {"dataset": "FLORES-200 devtest", "baselines": baselines}
    path = root / "routing" / "routing-report.json"
    if path.is_file():
        payload["routing"] = json.loads(path.read_bytes())
        payload["routing_freeze"] = json.loads((path.parent / "freeze.json").read_bytes())
    for name, source in (("domain_transfer", domain_transfer), ("language_transfer", language_transfer), ("live", live)):
        if source is not None:
            payload[name] = json.loads(source.read_bytes())
    if adaptation is not None:
        import numpy as np
        from sacrebleu.metrics import CHRF
        from research.flores_routing import paired_interval

        freeze = adaptation / "freeze.json"
        report = json.loads((adaptation / "report.json").read_bytes())
        if report["freeze_sha256"] != digest(freeze):
            raise ValueError("Adaptation report differs from the verified freeze")
        path = adaptation / "predictions.json"
        adapted = json.loads(path.read_bytes())
        if report["predictions_sha256"] != digest(path) or any(
                report[key] != value for key, value in summarize(adapted).items()):
            raise ValueError("Adaptation metrics differ from their saved predictions")
        baseline_path = root / "marian-hi" / "devtest" / "en-hi" / "predictions.jsonl"
        baseline = {row["id"]: row for row in map(json.loads, baseline_path.read_bytes().splitlines())}
        metric = CHRF(word_order=2)
        differences = []
        for row in adapted:
            base = baseline[row["id"]]
            if any(base[key] != row[key] for key in ("source", "reference", "group")):
                raise ValueError("Adapted predictions are misaligned with the baseline")
            scores = [metric.sentence_score(record["hypothesis"], [row["reference"]]).score
                      if record["hypothesis"] else 0.0 for record in (base, row)]
            differences.append(scores[1] - scores[0])
        differences = np.asarray(differences)
        payload["adaptation"] = {"report": report, "freeze": json.loads(freeze.read_bytes()),
                                 "paired_mean_segment_chrf_pp_gain": float(differences.mean()),
                                 "paired_95_document_interval": paired_interval(adapted, differences),
                                 "baseline_prediction_sha256": digest(baseline_path)}
    write_json(output, payload)
    if browser is not None:
        write_json(browser, {
            "dataset": payload["dataset"],
            "baselines": [{"alias": row["alias"], "direction": row["direction"], "examples": row["examples"],
                           "bleu": row["all"]["bleu"], "chrf_pp": row["all"]["chrf_pp"],
                           "batch_size": row["batch_size"], "p95_batch_ms": row["p95_batch_ms"],
                           "examples_per_second": row["warm_examples_per_second"]} for row in baselines],
            "routing": payload.get("routing"),
            "live": payload.get("live"),
        })
    make_figures(payload, figures)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for positional in ("root", "output", "figures"):
        parser.add_argument(positional, type=Path)
    parser.add_argument("--browser", type=Path)
    parser.add_argument("--domain-transfer", type=Path)
    parser.add_argument("--language-transfer", type=Path)
    parser.add_argument("--live", type=Path)
    parser.add_argument("--adaptation", type=Path)
    publish(**vars(parser.parse_args()))


if __name__ == "__main__":
    main()
