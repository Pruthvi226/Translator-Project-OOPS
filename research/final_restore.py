"""Verify a clean local LoRA restore with representative regenerated predictions."""
import argparse
import json
import shutil
from pathlib import Path

import torch

from research.adapt_marian import load_model
from research.qe.data import digest, write_json


def restore(original, clean, output, model_path):
    freeze = json.loads((original / "freeze.json").read_bytes())
    checkpoint = freeze["checkpoint"]
    if Path(checkpoint).name != checkpoint:
        raise ValueError("Invalid checkpoint basename")
    clean.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(original / checkpoint, clean / checkpoint)
    sha = digest(clean / checkpoint)
    if sha != freeze["checkpoint_sha256"]:
        raise ValueError("Restored checkpoint bytes differ from the selected hash")
    files = {p.name: digest(p) for p in sorted(model_path.iterdir()) if p.is_file()}
    if files != freeze["config"]["model_files_sha256"]:
        raise ValueError("The base checkpoint differs from the training manifest")
    tokenizer, model = load_model(model_path, "cuda")
    state = torch.load(clean / checkpoint, weights_only=True, map_location="cpu")
    model.load_state_dict(state["adapter"], strict=False)
    model.half().eval()
    prior = json.loads((original / "predictions.json").read_bytes())[:64]
    tokens = tokenizer([row["source"] for row in prior], return_tensors="pt", padding=True,
                       truncation=True, max_length=256).to("cuda")
    with torch.inference_mode():
        result = tokenizer.batch_decode(model.generate(**tokens, num_beams=1, max_new_tokens=128),
                                        skip_special_tokens=True)
    with open(clean / "regenerated.txt", "w", encoding="utf-8") as stream:
        stream.write("\n".join(text.strip() for text in result) + "\n")
    write_json(output, {"scope": "local clean directory, fresh process", "checkpoint_sha256": sha,
                        "predictions_reconstructed": len(prior),
                        "exact_matches": sum(hyp.strip() == row["hypothesis"] for hyp, row in zip(result, prior, strict=True)),
                        "regenerated_sha256": digest(clean / "regenerated.txt")})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original", type=Path, default=Path("research-runs/marian-lora"))
    parser.add_argument("--clean", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model", type=Path, default=Path("research-data/models/marian-hi"))
    args = parser.parse_args()
    restore(args.original, args.clean, args.out, args.model)


if __name__ == "__main__":
    main()
