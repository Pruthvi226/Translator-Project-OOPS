"""Render a frozen QE comparison as a publication figure."""
import argparse
import json
from pathlib import Path


def plot(report, output):
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    data = json.loads(report.read_bytes())
    figure, axes = plt.subplots(1, 3, figsize=(10.5, 3.5), layout="constrained")
    precision_recall, reliability, selective = axes
    precision_recall.axhline(data["prevalence"], color="gray", linestyle="--", linewidth=1)
    reliability.plot([0, 1], [0, 1], color="gray", linestyle="--", linewidth=1)
    for key, label, color in (("classical", "Char TF–IDF logistic", "#11665c"),
                              ("neural", "XLM-R, two tuned layers", "#7f308c")):
        metrics = data[key]
        pr = metrics["pr_curve"]
        precision_recall.plot(pr["recall"], pr["precision"], label=label, color=color)
        bins = metrics["reliability_bins"]
        reliability.plot([item["mean_risk"] for item in bins],
                         [item["poor_fraction"] for item in bins], marker="o", markersize=3, color=color)
        rc = metrics["risk_coverage"]
        selective.plot(rc["coverage"], rc["risk"], color=color)
    labels = (("Precision–recall", "Recall", "Precision"),
              ("Reliability", "Mean predicted probability", "Observed low-DA fraction"),
              ("Selective prediction", "Coverage", "Low-DA fraction among accepted"))
    for axis, (title, xlabel, ylabel) in zip(axes, labels):
        axis.set(xlim=(0, 1), ylim=(0, 1), title=title, xlabel=xlabel, ylabel=ylabel)
        axis.grid(alpha=0.15)
    precision_recall.legend(loc="lower left", fontsize=8)
    figure.suptitle(f"English–Hindi QE · {data['n']:,} held-out candidates")
    figure.savefig(output, dpi=200)
    plt.close(figure)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("output", type=Path)
    plot(**vars(parser.parse_args()))
