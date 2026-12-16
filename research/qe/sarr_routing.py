"""Generate matched translations and replay routing against independent reference chrF++."""
import argparse
import json
import subprocess
import time
from pathlib import Path

import numpy as np

from .classical import score_sparse
from .data import Row, canonical, digest, load_partition, write_json
from .generation import DATA_REVISION, MODEL, REVISION, reference_sample

LIGHT = "Helsinki-NLP/opus-mt-en-hi"


def replay(quality, latency, tokens, poor, scores, threshold=.15):
    n = len(scores)
    rng = np.random.default_rng(17)
    escalate = scores[:, 0] > threshold
    cost_sensitive = scores[:, 0] > threshold + .05
    def metrics(choose, initial, accepted=None):
        rows = np.arange(n)
        selected = quality[rows, choose]
        times = latency[rows, choose] + latency[:, 0] * (initial & (choose == 1))
        token_counts = tokens[rows, choose] + tokens[:, 0] * (initial & (choose == 1))
        if accepted is None:
            accepted = np.ones(n, dtype=bool)
        return {"mean_chrf_pp": float(selected[accepted].mean()) if accepted.any() else None,
                "proxy_risk": float(poor[rows, choose][accepted].mean()) if accepted.any() else None,
                "coverage": float(accepted.mean()), "alternative_fraction": float(choose.mean()),
                "p50_p95_p99_ms": np.percentile(times, [50, 95, 99]).tolist(),
                "mean_generated_tokens": float(token_counts.mean()),
                "mean_improvement_when_escalated": float((selected - quality[:, 0])[choose == 1].mean())
                if initial and choose.any() else None}

    best = (quality[:, 1] > quality[:, 0]).astype(int)
    random = []
    for _ in range(100):
        choice = np.zeros(n, dtype=int)
        choice[rng.choice(n, escalate.sum(), replace=False)] = 1
        random.append(metrics(choice, True))
    random_mean = {key: np.asarray([row[key] for row in random]).mean(axis=0).tolist()
                   if random[0][key] is not None else None for key in random[0]}
    return {
        "always_marian": metrics(np.zeros(n, dtype=int), False),
        "always_nllb": metrics(np.ones(n, dtype=int), False),
        "classical_qe_routing": metrics(escalate.astype(int), True),
        "recheck_and_abstain": metrics(escalate.astype(int), True,
                                      scores[np.arange(n), escalate.astype(int)] <= threshold),
        "fixed_surcharge_routing": metrics(cost_sensitive.astype(int), True),
        "random_rate_matched": random_mean,
        "oracle_quality_ceiling": {"mean_chrf_pp": float(quality[np.arange(n), best].mean())},
    }


def benchmark(corpus, data, classical, output, light_revision, n, device):
    import torch
    from sacrebleu.metrics import CHRF
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    excluded = {canonical(row.source) for split in ("train", "validation", "calibration", "test")
                for row in load_partition(data, split)}
    sample = reference_sample(corpus, excluded, n)
    if n < 1 or len(sample) != n:
        raise ValueError("Insufficient eligible reference pairs")
    raw = []
    for name, revision in ((LIGHT, light_revision), (MODEL, REVISION)):
        nllb = name == MODEL
        language = {"src_lang": "eng_Latn"} if nllb else {}
        tokenizer = AutoTokenizer.from_pretrained(name, revision=revision, **language)
        model = AutoModelForSeq2SeqLM.from_pretrained(name, revision=revision, weights_only=True,
                                                     dtype=torch.float16 if device == "cuda" else torch.float32)
        model.to(device).eval()
        options = {"forced_bos_token_id": tokenizer.convert_tokens_to_ids("hin_Deva")} if nllb else {}

        def generate(source):
            begin = time.perf_counter()
            inputs = tokenizer(source, return_tensors="pt", truncation=True, max_length=256).to(device)
            with torch.inference_mode():
                output = model.generate(**inputs, max_new_tokens=128, num_beams=1, **options)
            candidate = tokenizer.decode(output[0], skip_special_tokens=True)
            return candidate, (time.perf_counter() - begin) * 1000, output.shape[1] - 1

        generate(sample[0][0])
        raw.append([generate(source) for source, _ in sample])

    metric = CHRF(word_order=2)
    quality = np.array([[metric.sentence_score(rows[i][0], [reference]).score for rows in raw]
                        for i, (_, reference) in enumerate(sample)])
    metric.corpus_score([value[0] for value in raw[0]], [[reference for _, reference in sample]])
    latency = np.array([[rows[i][1] for rows in raw] for i in range(n)])
    tokens = np.array([[rows[i][2] for rows in raw] for i in range(n)])
    model_path = classical / "char_tfidf.json"
    fit = json.loads((classical / "fit.json").read_bytes())
    if fit["char_tfidf_sha256"] != digest(model_path) or fit["dataset_sha256"] != digest(data / "manifest.json"):
        raise ValueError("Classical metadata does not match")
    artifact = json.loads(model_path.read_bytes())
    probabilities = np.column_stack([
        score_sparse(artifact, [
            Row(dataset_id="COMTAIL", revision=DATA_REVISION, row_id=str(i), source=source,
                hypothesis=rows[i][0] or "∅", score_std=0) for i, (source, _) in enumerate(sample)
        ]) for rows in raw
    ])
    write_json(output, {"schema": 1, "scope": "automatic_reference_metric_exploratory",
                        "git_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
                        "models": {LIGHT: light_revision, MODEL: REVISION}, "n": n, "device": device,
                        "datasets": {"COMTAIL": DATA_REVISION}, "corpus_sha256": digest(corpus),
                        "qe_model_sha256": digest(model_path), "chrf_signature": str(metric.get_signature()),
                        "poor_proxy_below_chrf": 45, "qe_routing_threshold": .15, "fixed_surcharge": .05,
                        "policies": replay(quality, latency, tokens, quality < 45, probabilities)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("corpus", "data", "classical", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--light-revision", required=True)
    parser.add_argument("--n", type=int, default=64)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    benchmark(**vars(parser.parse_args()))
