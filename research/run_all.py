"""Run a frozen local benchmark profile without calling paid providers."""
import argparse
import json
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_bytes())
    for step in config["steps"]:
        if "route" in step:
            command = ["research.flores_routing", step["route"], str(args.out), str(args.out / "routing")]
        else:
            command = ["research.multilingual", "--out", str(args.out), "--device", config["device"],
                       "--batch-size", str(config["batch_size"]), *step["inference"]]
        subprocess.run([sys.executable, "-m", *command], check=True)


if __name__ == "__main__":
    main()
