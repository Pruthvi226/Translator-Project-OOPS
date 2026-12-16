"""Plot measured SARR calibration, selection and policy trade-offs."""
import argparse
import json
from pathlib import Path


def plot(directory, output):
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    experiment = json.loads((directory / "sarr-experiment.json").read_bytes())
    routing = json.loads((directory / "sarr-routing.json").read_bytes())
    fig, (calibration, selection, tradeoff) = plt.subplots(1, 3, figsize=(12, 3.8), layout="constrained")
    scenarios = experiment["controlled_prior_scenarios"]
    for field, label, color in (("uncorrected_brier", "Uncorrected", "#13665e"),
                                ("bbse_brier", "Alarm-gated BBSE", "#7b3b81"),
                                ("oracle_brier", "Oracle prior", "#555555")):
        calibration.plot([float(x) for x in scenarios], [x[field] for x in scenarios.values()],
                         "o-", color=color, label=label)
    calibration.set(xlabel="Simulated low-DA prevalence", ylabel="Mean Brier score", title="Calibration")
    calibration.legend(fontsize=8)
    budgets = experiment["selective"]
    selection.bar(budgets.keys(), [result["coverage"] for result in budgets.values()], color="#13665e")
    selection.set(xlabel="Nominal risk budget", ylabel="Observed coverage", ylim=(0, 1), title="Selection")
    for key, label in (("always_marian", "Marian"), ("always_nllb", "NLLB"), ("classical_qe_routing", "QE routing"),
                       ("random_rate_matched", "Random")):
        row = routing["policies"][key]
        xy = row["p50_p95_p99_ms"][1], row["mean_chrf_pp"]
        tradeoff.scatter(*xy, color="#7b3b81")
        tradeoff.annotate(label, xy, xytext=(4, 5), textcoords="offset points", fontsize=8)
    tradeoff.set(xlabel="Generation p95 (ms)", ylabel="Mean segment chrF++", title="Matched routing")
    tradeoff.margins(x=.20, y=.15)
    for axis in (calibration, selection, tradeoff):
        axis.grid(alpha=.18)
    fig.savefig(output, dpi=190)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    plot(**vars(parser.parse_args()))
