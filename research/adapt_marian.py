"""Train a small LoRA adapter on grouped FLORES-200 development data."""
import argparse
import json
import math
import subprocess
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

from research.flores_routing import roles_for
from research.multilingual import ARCHIVE_SHA256, MODELS, read_split, summarize
from research.qe.data import canonical, digest, write_json


class LoRALinear(nn.Module):
    def __init__(self, linear, rank=8):
        super().__init__()
        self.base = linear
        self.down = nn.Linear(linear.in_features, rank, bias=False)
        self.up = nn.Linear(rank, linear.out_features, bias=False)
        nn.init.kaiming_uniform_(self.down.weight, a=math.sqrt(5))
        nn.init.zeros_(self.up.weight)

    def forward(self, inputs):
        return self.base(inputs) + self.up(self.down(inputs))


def load_model(path, device):
    tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
    model = AutoModelForSeq2SeqLM.from_pretrained(path, local_files_only=True, weights_only=True)
    model.requires_grad_(False)
    for layer in model.model.decoder.layers[-2:]:
        attention = layer.encoder_attn
        attention.q_proj = LoRALinear(attention.q_proj)
        attention.v_proj = LoRALinear(attention.v_proj)
    return tokenizer, model.to(device)


def batches(rows, size, generator=None):
    indices = generator.permutation(len(rows)) if generator is not None else np.arange(len(rows))
    for start in range(0, len(rows), size):
        yield [rows[index] for index in indices[start:start + size]]


def tokenized_batch(tokenizer, batch, device):
    tokens = tokenizer([row["source"] for row in batch], return_tensors="pt", padding=True,
                       truncation=True, max_length=256).to(device)
    labels = tokenizer(text_target=[row["reference"] for row in batch], return_tensors="pt",
                       padding=True, truncation=True, max_length=128).input_ids.to(device)
    labels[labels == tokenizer.pad_token_id] = -100
    return tokens, labels


def train(args, development, tokenizer, model):
    roles = roles_for(development)
    train_rows, validate_rows = ([row for row, keep in zip(development, roles[role], strict=True) if keep]
                                  for role in ("train", "validation"))
    parameters = {name: parameter for name, parameter in model.named_parameters() if parameter.requires_grad}
    optimizer = torch.optim.AdamW(parameters.values(), lr=3e-4, weight_decay=0.01)
    training_steps = math.ceil(len(train_rows) / args.batch_size)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs * training_steps)
    manifest_path = args.out / "manifest.json"
    config = {"epochs": args.epochs, "batch_size": args.batch_size, "seed": args.seed,
              "device": args.device, "training_count": len(train_rows), "validation_count": len(validate_rows),
              "git_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
              "dataset_sha256": ARCHIVE_SHA256, "model": MODELS["marian-hi"][0], "revision": MODELS["marian-hi"][1],
              "model_files_sha256": {p.name: digest(p) for p in sorted(args.model.iterdir()) if p.is_file()},
              "rank": 8, "optimizer": "AdamW", "learning_rate": 3e-4, "weight_decay": 0.01,
              "scheduler": "cosine annealing", "gradient_clip_norm": 1.0, "train_dtype": "float32",
              "trainable_parameters": sum(param.numel() for param in parameters.values())}
    if manifest_path.exists():
        if config != json.loads(manifest_path.read_bytes()):
            raise ValueError("Resume configuration changed")
    else:
        write_json(manifest_path, config)
    history = []
    completed = sorted(args.out.glob("epoch-*.pt"))
    if completed:
        state = torch.load(completed[-1], map_location="cpu", weights_only=True)
        model.load_state_dict(state["adapter"], strict=False)
        optimizer.load_state_dict(state["optimizer"])
        scheduler.load_state_dict(state["scheduler"])
        history = state["history"]
        torch.random.set_rng_state(state["cpu_rng"])
        if args.device == "cuda":
            torch.cuda.set_rng_state(state["cuda_rng"])
    for epoch in range(len(history), args.epochs):
        started = time.perf_counter()
        model.train()
        train_loss, train_tokens = 0.0, 0
        rng = np.random.default_rng(args.seed + epoch)
        for batch in batches(train_rows, args.batch_size, rng):
            optimizer.zero_grad(set_to_none=True)
            tokens, labels = tokenized_batch(tokenizer, batch, args.device)
            loss = model(**tokens, labels=labels, use_cache=False).loss
            if not torch.isfinite(loss):
                raise ValueError("Non-finite training loss")
            loss.backward()
            nn.utils.clip_grad_norm_(parameters.values(), max_norm=1.0)
            optimizer.step()
            scheduler.step()
            count = int(labels.ne(-100).sum())
            train_loss += float(loss.detach()) * count
            train_tokens += count
        model.eval()
        validation_loss, validation_tokens = 0.0, 0
        with torch.inference_mode():
            for batch in batches(validate_rows, args.batch_size):
                tokens, labels = tokenized_batch(tokenizer, batch, args.device)
                count = int(labels.ne(-100).sum())
                validation_loss += float(model(**tokens, labels=labels, use_cache=False).loss) * count
                validation_tokens += count
        history.append({"epoch": epoch + 1, "training_loss": train_loss / train_tokens,
                        "validation_loss": validation_loss / validation_tokens, "seconds": time.perf_counter() - started})
        path = args.out / f"epoch-{epoch + 1:03d}.pt"
        temporary = path.with_suffix(".partial")
        torch.save({"adapter": {name: parameter.detach().cpu() for name, parameter in parameters.items()},
                    "optimizer": optimizer.state_dict(), "scheduler": scheduler.state_dict(), "history": history,
                    "cpu_rng": torch.random.get_rng_state(),
                    "cuda_rng": torch.cuda.get_rng_state() if args.device == "cuda" else None}, temporary)
        temporary.replace(path)
        print(history[-1], flush=True)
    best = min(history, key=lambda entry: entry["validation_loss"])
    selected = args.out / f"epoch-{best['epoch']:03d}.pt"
    write_json(args.out / "freeze.json", {"config": config, "history": history, "checkpoint": selected.name,
                                         "checkpoint_sha256": digest(selected)})


def evaluate(args, development, tokenizer, model):
    freeze = json.loads((args.out / "freeze.json").read_bytes())
    selected = args.out / freeze["checkpoint"]
    if digest(selected) != freeze["checkpoint_sha256"]:
        raise ValueError("Adaptation checkpoint checksum mismatch")
    current_hashes = {p.name: digest(p) for p in sorted(args.model.iterdir()) if p.is_file()}
    if current_hashes != freeze["config"]["model_files_sha256"]:
        raise ValueError("Adapter base differs from the frozen checkpoint")
    checkpoint = torch.load(selected, map_location="cpu", weights_only=True)
    model.load_state_dict(checkpoint["adapter"], strict=False)
    if args.device == "cuda":
        model.half()
    model.eval()
    sources = {canonical(row["source"]) for row in development}
    groups = {row["group"] for row in development}
    rows = [row for row in read_split(args.archive, "en-hi", "devtest")
            if row["group"] not in groups and canonical(row["source"]) not in sources]
    records = []
    for batch in batches(rows, args.batch_size):
        start = time.perf_counter()
        inputs = tokenizer([row["source"] for row in batch], return_tensors="pt", padding=True,
                           truncation=True, max_length=256).to(args.device)
        with torch.inference_mode():
            output = model.generate(**inputs, num_beams=1, max_new_tokens=128)
        decoded = tokenizer.batch_decode(output, skip_special_tokens=True)
        elapsed = (time.perf_counter() - start) * 1000
        records.extend({**row, "hypothesis": hypothesis.strip(), "batch_ms": elapsed, "batch_offset": index}
                       for index, (row, hypothesis) in enumerate(zip(batch, decoded, strict=True)))
    path = args.out / "predictions.json"
    write_json(path, records)
    write_json(args.out / "report.json", {**summarize(records), "predictions_sha256": digest(path),
                                         "freeze_sha256": digest(args.out / "freeze.json")})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("fit", "evaluate"))
    parser.add_argument("--archive", type=Path, default=Path("research-data/flores200.tar.gz"))
    parser.add_argument("--model", type=Path, default=Path("research-data/models/marian-hi"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--device", choices=("cuda", "cpu"), default="cuda")
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--batch-size", type=int, default=8)
    args = parser.parse_args()
    if args.epochs < 1 or args.batch_size < 1:
        parser.error("Epochs and batch size must be positive")
    if digest(args.archive) != ARCHIVE_SHA256:
        raise ValueError("FLORES-200 archive SHA-256 mismatch")
    args.out.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(args.seed)
    tokenizer, model = load_model(args.model, args.device)
    development = read_split(args.archive, "en-hi", "dev")
    command = train if args.stage == "fit" else evaluate
    command(args, development, tokenizer, model)


if __name__ == "__main__":
    main()
