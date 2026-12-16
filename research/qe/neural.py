"""Single-device XLM-R adaptation and resumable training."""
import hashlib
import json
import os
import random
import re
import subprocess
import time
from pathlib import Path

import numpy as np
import torch
from scipy.optimize import minimize_scalar
from scipy.special import expit
from sklearn.metrics import average_precision_score
from torch import nn
from transformers import AutoTokenizer, XLMRobertaConfig, XLMRobertaModel

from .data import digest, load_partition, write_json


class Estimator(nn.Module):
    def __init__(self, encoder, tuned_layers):
        super().__init__()
        self.encoder = encoder.requires_grad_(False)
        for module in list(encoder.encoder.layer)[-tuned_layers:] if tuned_layers else []:
            module.requires_grad_(True)
        self.head = nn.Sequential(nn.Dropout(0.1), nn.Linear(encoder.config.hidden_size, 1))
        self.tuned_layers = tuned_layers

    def forward(self, inputs):
        if not self.tuned_layers:
            self.encoder.eval()
        encoded = self.encoder(**inputs).last_hidden_state[:, 0]
        return self.head(encoded).squeeze(-1)


def build(checkpoint, revision, fixture, layers):
    if fixture:
        config = XLMRobertaConfig(vocab_size=1024, hidden_size=48, num_hidden_layers=2,
                                  num_attention_heads=4, intermediate_size=96)
        return Estimator(XLMRobertaModel(config, add_pooling_layer=False), layers), None
    encoder = XLMRobertaModel.from_pretrained(checkpoint, revision=revision, add_pooling_layer=False,
                                               use_safetensors=True)
    tokenizer = AutoTokenizer.from_pretrained(checkpoint, revision=revision)
    return Estimator(encoder, layers), tokenizer


def batch_inputs(rows, tokenizer, device):
    if tokenizer is not None:
        batch = tokenizer([r.source for r in rows], [r.hypothesis for r in rows],
                          truncation="longest_first", max_length=256, padding=True,
                          pad_to_multiple_of=8, return_tensors="pt")
        return dict(batch.to(device))

    def ids(text):
        return [4 + int.from_bytes(hashlib.sha256(word.encode()).digest()[:4], "big") % 1020
                for word in text.split()[:24]]

    sequences = [[0, *ids(r.source), 2, 2, *ids(r.hypothesis), 2] for r in rows]
    width = max(map(len, sequences))
    tokens = torch.tensor([seq + [1] * (width - len(seq)) for seq in sequences], device=device)
    return {"input_ids": tokens, "attention_mask": tokens.ne(1)}


@torch.inference_mode()
def predict(model, tokenizer, rows, device, size):
    model.eval()
    logits = [model(batch_inputs(rows[i:i + size], tokenizer, device)).float().cpu()
              for i in range(0, len(rows), size)]
    return torch.cat(logits).numpy()


def atomic_save(state, path):
    temporary = path.with_suffix(".partial")
    torch.save(state, temporary)
    os.replace(temporary, path)


def train_neural(data, output, seed, epochs, microbatch, accumulation, layers, checkpoint,
                 revision, device, resume=False, stop_after_epoch=None):
    data, output = Path(data), Path(output)
    manifest = json.loads((data / "manifest.json").read_bytes())
    fixture = manifest["evidence"]["scope"] == "synthetic_smoke"
    if not fixture and (not revision or not re.fullmatch("[0-9a-f]{40}", revision) or not checkpoint):
        raise ValueError("Licensed training requires a model ID and pinned 40-character revision")
    if device == "cuda" and not torch.cuda.is_available():
        raise ValueError("CUDA was requested and is unavailable")
    if min(epochs, microbatch, accumulation) < 1 or layers not in (0, 2, 4):
        raise ValueError("Invalid training parameters")
    if stop_after_epoch is not None and not 1 <= stop_after_epoch <= epochs:
        raise ValueError("Stop epoch must be within the training schedule")
    config = {"seed": seed, "epochs": epochs, "layers": layers, "checkpoint": checkpoint,
              "revision": revision, "fixture": fixture, "dataset": digest(data / "manifest.json"),
              "microbatch": microbatch, "accumulation": accumulation, "device": device}
    rng = random.Random(seed)
    torch.manual_seed(seed)
    train, valid, calibration = [load_partition(data, name) for name in ("train", "validation", "calibration")]
    model, tokenizer = build(checkpoint, revision, fixture, layers)
    model.to(device)
    decay, no_decay = [], []
    for name, parameter in model.encoder.named_parameters():
        if parameter.requires_grad:
            (no_decay if name.endswith("bias") or "LayerNorm" in name else decay).append(parameter)
    optimizer = torch.optim.AdamW([
        {"params": decay, "lr": 2e-5, "weight_decay": 0.01},
        {"params": no_decay, "lr": 2e-5, "weight_decay": 0.0},
        {"params": model.head[1].weight, "lr": 1e-4, "weight_decay": 0.01},
        {"params": model.head[1].bias, "lr": 1e-4, "weight_decay": 0.0},
    ])
    total_steps = epochs * ((len(train) + microbatch * accumulation - 1) // (microbatch * accumulation))
    warmup = int(total_steps * 0.1)
    scheduler = torch.optim.lr_scheduler.LambdaLR(
        optimizer, lambda step: (step + 1) / warmup if step < warmup
        else max(0, total_steps - step) / max(1, total_steps - warmup)
    )
    scaler = torch.amp.GradScaler("cuda", enabled=device == "cuda")
    best, stale, history, start = -1.0, 0, [], 0
    output.mkdir(parents=True, exist_ok=resume)
    latest = output / "latest.pt"
    if resume:
        # Resume only checkpoint files created by this trainer in trusted local storage.
        state = torch.load(latest, map_location="cpu", weights_only=True)
        if state["config"] != config:
            raise ValueError("Resume settings or dataset differ from recorded training configuration")
        model.load_state_dict(state["model"])
        optimizer.load_state_dict(state["optimizer"])
        scheduler.load_state_dict(state["scheduler"])
        scaler.load_state_dict(state["scaler"])
        torch.set_rng_state(state["torch_rng"])
        if device == "cuda":
            torch.cuda.set_rng_state(state["cuda_rng"])
        rng.setstate(state["sampler_rng"])
        best, stale, history, start = state["best"], state["stale"], state["history"], state["epoch"] + 1
    started = time.perf_counter()
    if device == "cuda":
        torch.cuda.reset_peak_memory_stats()
    for epoch in range(start, epochs) if stale < 2 else ():
        model.train()
        order = rng.sample(train, len(train))
        block = microbatch * accumulation
        for left in range(0, len(order), block):
            window = order[left:left + block]
            optimizer.zero_grad(set_to_none=True)
            for i in range(0, len(window), microbatch):
                rows = window[i:i + microbatch]
                labels = torch.tensor([r.label for r in rows], device=device, dtype=torch.float32)
                with torch.autocast(device, dtype=torch.float16, enabled=device == "cuda"):
                    logits = model(batch_inputs(rows, tokenizer, device))
                    loss = nn.functional.binary_cross_entropy_with_logits(
                        logits, labels, reduction="sum") / len(window)
                if not bool(torch.isfinite(loss)):
                    raise ValueError("Encountered non-finite training loss")
                scaler.scale(loss).backward()
            scaler.unscale_(optimizer)
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            previous_scale = scaler.get_scale()
            scaler.step(optimizer)
            scaler.update()
            if scaler.get_scale() >= previous_scale:
                scheduler.step()
        logits = predict(model, tokenizer, valid, device, microbatch)
        ap = float(average_precision_score([r.label for r in valid], logits))
        history.append({"epoch": epoch + 1, "validation_ap": ap})
        if ap > best:
            best, stale = ap, 0
            atomic_save(model.state_dict(), output / "best.pt")
        else:
            stale += 1
        atomic_save({"epoch": epoch, "config": config, "best": best, "stale": stale, "history": history,
                     "model": model.state_dict(), "optimizer": optimizer.state_dict(),
                     "scheduler": scheduler.state_dict(), "scaler": scaler.state_dict(),
                     "torch_rng": torch.get_rng_state(), "sampler_rng": rng.getstate(),
                     "cuda_rng": torch.cuda.get_rng_state() if device == "cuda" else None}, latest)
        if stale >= 2 or (stop_after_epoch is not None and epoch + 1 >= stop_after_epoch):
            break
    if stop_after_epoch is not None and len(history) < epochs and stale < 2:
        return
    model.load_state_dict(torch.load(output / "best.pt", map_location="cpu", weights_only=True))
    logits = predict(model, tokenizer, calibration, device, microbatch)
    labels = np.array([r.label for r in calibration])

    def objective(log_temperature):
        z = logits / np.exp(log_temperature)
        return np.mean(np.logaddexp(0, z) - labels * z)
    fit = minimize_scalar(objective, bounds=(-4, 4), method="bounded")
    if not fit.success:
        raise ValueError("Temperature fit failed")
    write_json(output / "fit.json", {
        "config": config, "history": history,
        "git_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "torch_version": str(torch.__version__),
        "threshold": float(np.quantile(expit(logits / np.exp(fit.x)), 0.8, method="higher")), "temperature": float(np.exp(fit.x)),
        "best_sha256": digest(output / "best.pt"), "latest_sha256": digest(latest),
        "session_seconds": time.perf_counter() - started,
        "peak_cuda_bytes": torch.cuda.max_memory_allocated() if device == "cuda" else None,
    })
