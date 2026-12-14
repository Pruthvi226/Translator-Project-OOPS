"""Resume the external evaluation or exercise genuine CPU inference."""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import yaml

from research.qe.data import digest, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    config = yaml.safe_load(args.config.read_bytes())
    run = Path(config["run"])
    run.mkdir(parents=True, exist_ok=True)
    ledger = run / "ledger.json"
    entries = json.loads(ledger.read_bytes()) if ledger.exists() else []

    def execute(label, module, *params):
        started = time.perf_counter()
        command = [sys.executable, "-m", module, *map(str, params)]
        result = subprocess.run(command, check=False)
        entries.append({"stage": label, "module": module, "arguments": list(map(str, params)),
                        "return_code": result.returncode, "seconds": time.perf_counter() - started})
        write_json(ledger, entries)
        result.check_returncode()

    shared = ("--device", config["device"], "--batch", config["batch"])
    if config["mode"] == "development_smoke":
        execute("cpu-smoke", "research.final_inference", *shared, "--model", "marian-hi", "--direction", "en-hi",
                "--development", "research-data/flores200.tar.gz", "--limit", 4, "--out", run)
        return
    dataset = Path(config["dataset"])
    freeze_path = run / "evaluation-freeze.json"
    policy = run / "benefit.json"
    protocol = Path("docs/research/final/CONFIRMATORY_PROTOCOL.md")
    if not freeze_path.exists():
        if not (dataset / "dataset.json").exists():
            execute("prepare-external", "research.final_protocol", "--output", dataset)
        execute("fit-development", "research.final_benefit", "--new", run / "development", "--out", policy)
    hashes = {f"{key}_sha256": digest(path) for key, path in (
        ("policy", policy), ("dataset", dataset / "dataset.json"), ("protocol", protocol),
        ("evaluation_code", Path(__file__).with_name("final_evaluate.py")),
        ("inference_code", Path(__file__).with_name("final_inference.py")))}
    if freeze_path.exists() and json.loads(freeze_path.read_bytes()) != hashes:
        raise ValueError("The inputs or implementation of an existing evaluation freeze have changed")
    if not freeze_path.exists():
        write_json(freeze_path, hashes)
    for pair in config["directions"]:
        for alias in (f"marian-{pair[-2:]}", "nllb"):
            execute(f"external-{pair}-{alias}", "research.final_inference", *shared, "--model", alias, "--direction",
                    pair, "--input", dataset, "--out", run / "external" / pair / alias)
    execute("score-external", "research.final_evaluate", "--dataset", dataset, "--run", run / "external",
            "--policy", policy, "--freeze", freeze_path, "--out", run / "external-report.json")


if __name__ == "__main__":
    main()
