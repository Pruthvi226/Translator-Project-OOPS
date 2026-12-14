"""Independently reconstruct historical headline metrics and verify artifact pins."""
import argparse
import json
from pathlib import Path

import numpy as np

from research.flores_routing import calibrate, paired_interval, paths, probabilities, read_pairs
from research.qe.data import canonical, digest, write_json


def verify(runs):
    import joblib
    from sacrebleu.metrics import CHRF

    historical = runs / "flores-main"
    route = historical / "routing"
    frozen = json.loads((route / "freeze.json").read_bytes())
    published = json.loads((route / "routing-report.json").read_bytes())
    checkpoint = route / "routing.joblib"
    if digest(checkpoint) != frozen["artifact_sha256"]:
        raise ValueError("Historical routing checkpoint digest changed")
    if [digest(p) for p in paths(historical, "devtest")] != published["test_prediction_sha256"]:
        raise ValueError("Historical paired raw predictions changed")
    if [digest(p) for p in paths(historical, "dev")] != frozen["development_sha256"]:
        raise ValueError("Historical development role inputs changed")
    rows, x, light, heavy = read_pairs(paths(historical, "devtest"))
    development, *_ = read_pairs(paths(historical, "dev"))
    train_sources = {canonical(r["source"]) for r in development}
    train_groups = {r["group"] for r in development}
    mask = np.asarray([canonical(r["source"]) not in train_sources and r["group"] not in train_groups for r in rows])
    rows = [r for r, keep in zip(rows, mask, strict=True) if keep]
    light, heavy = light[mask], heavy[mask]
    model = joblib.load(checkpoint)
    ensemble = probabilities(model["models"], x[mask][:, model["columns"]])
    selected = calibrate(model, ensemble.mean(axis=0)) + model["gamma"] * ensemble.std(axis=0) >= model["cutoff"]
    gain = heavy - light
    reconstructed = {"examples": len(rows), "article_groups": len({r["group"] for r in rows}),
                     "excluded": int((~mask).sum()), "always_marian": float(light.mean()),
                     "always_nllb": float(heavy.mean()), "router": float(np.where(selected, heavy, light).mean()),
                     "escalation_fraction": float(selected.mean()),
                     "gain_over_matched_random": float(np.mean((selected.astype(float) - selected.mean()) * gain)),
                     "paired_interval": paired_interval(rows, (selected.astype(float) - selected.mean()) * gain)}
    if not np.isclose(reconstructed["router"], published["policies"]["development_frozen"]["mean_segment_chrf_pp"]):
        raise ValueError("Historical router result does not reproduce")
    if not np.allclose(reconstructed["paired_interval"],
                       published["policies"]["development_frozen"]["delta_95_document_bootstrap"]):
        raise ValueError("Historical paired interval does not reproduce")
    adapter = runs / "marian-lora"
    adapter_freeze = json.loads((adapter / "freeze.json").read_bytes())
    adapter_name = adapter_freeze["checkpoint"]
    if Path(adapter_name).name != adapter_name or digest(adapter / adapter_name) != adapter_freeze["checkpoint_sha256"]:
        raise ValueError("Historical LoRA adapter digest changed")
    rows = json.loads((adapter / "predictions.json").read_bytes())
    score = CHRF(word_order=2).corpus_score([r["hypothesis"] for r in rows], [[r["reference"] for r in rows]]).score
    reconstructed["adapted_marian_corpus_chrf_pp"] = score
    reconstructed["adapter_sha256"] = adapter_freeze["checkpoint_sha256"]
    return reconstructed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, default=Path("research-runs"))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = verify(args.runs)
    if args.out:
        write_json(args.out, result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
