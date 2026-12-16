"""Populate or verify the local cache from pinned public releases."""
import argparse
import json
import shutil
from pathlib import Path
from urllib.request import urlopen

from research.multilingual import MODELS
from research.qe.data import digest


def materialize(url, path, sha256, verify_only):
    if path.is_file():
        if digest(path) != sha256:
            raise ValueError(f"Checksum mismatch for existing file {path}")
        return
    if verify_only:
        raise FileNotFoundError(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(path.suffix + ".partial")
    try:
        with urlopen(url, timeout=60) as response, partial.open("wb") as destination:
            shutil.copyfileobj(response, destination, length=1024 * 1024)
        if digest(partial) != sha256:
            raise ValueError(f"Downloaded bytes do not match {path}")
        partial.replace(path)
    finally:
        partial.unlink(missing_ok=True)


def fetch(root, model_names, verify_only=False):
    manifest = json.loads((Path(__file__).with_name("configs") / "flores-inputs.json").read_bytes())
    archive = manifest["archive"]
    materialize(archive["url"], root / "flores200.tar.gz", archive["sha256"], verify_only)
    for alias in model_names:
        identifier, revision = MODELS[alias]
        for filename, sha256 in manifest["models"][alias].items():
            url = f"https://huggingface.co/{identifier}/resolve/{revision}/{filename}"
            materialize(url, root / "models" / alias / filename, sha256, verify_only)
    print(f"Verified the FLORES archive and checkpoints for {', '.join(model_names)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("research-data"))
    parser.add_argument("--models", choices=MODELS, nargs="+", default=list(MODELS))
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    fetch(args.root, args.models, args.verify_only)


if __name__ == "__main__":
    main()
