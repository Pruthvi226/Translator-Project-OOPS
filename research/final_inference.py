"""Run bounded local inference against frozen evaluation inputs."""
import argparse
import json
import time
from pathlib import Path

import torch
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

from research.multilingual import CODES, MODELS, read_split, sample, summarize
from research.qe.data import digest, write_json


class Engine:
    def __init__(self, alias, direction, models, device, optimized=None):
        self.torch_device = device
        self.alias = alias
        self.dtype = torch.float16 if device == "cuda" else torch.float32
        stage = time.perf_counter()
        snapshot = models / alias
        self.tokenizer = AutoTokenizer.from_pretrained(snapshot, local_files_only=True)
        self.bos = None
        if alias == "nllb":
            self.tokenizer.src_lang = CODES[direction[:2]]
            self.bos = CODES[direction[-2:]]
        if optimized:
            import ctranslate2

            self.optimized = ctranslate2.Translator(str(optimized), device=device,
                                                     compute_type="int8_float16" if device == "cuda" else "int8")
            self.model = None
        else:
            self.optimized = None
            self.model = AutoModelForSeq2SeqLM.from_pretrained(snapshot, local_files_only=True, weights_only=True,
                                                             dtype=self.dtype).to(device).eval()
        self.load_ms = (time.perf_counter() - stage) * 1000

    def translate(self, sources):
        if self.optimized:
            inputs = self.tokenizer(sources, truncation=True, max_length=256).input_ids
            tokens = [self.tokenizer.convert_ids_to_tokens(seq) for seq in inputs]
            kw = {"target_prefix": [[self.bos]] * len(tokens)} if self.bos else {}
            outputs = self.optimized.translate_batch(tokens, beam_size=1, max_decoding_length=128, **kw)
            returned = [output.hypotheses[0] for output in outputs]
            return [self.tokenizer.decode(self.tokenizer.convert_tokens_to_ids(seq), skip_special_tokens=True).strip()
                    for seq in returned]
        inputs = self.tokenizer(sources, return_tensors="pt", truncation=True, padding=True,
                                max_length=256).to(self.torch_device)
        kw = {"forced_bos_token_id": self.tokenizer.convert_tokens_to_ids(self.bos)} if self.bos else {}
        with torch.inference_mode():
            result = self.model.generate(**inputs, max_new_tokens=128, num_beams=1, **kw)
        return [text.strip() for text in self.tokenizer.batch_decode(result, skip_special_tokens=True)]


def generate(directory, rows, model, direction, args, source_hash):
    directory.mkdir(parents=True, exist_ok=True)
    manifest_path = directory / "manifest.json"
    snapshot = args.models / model
    manifest = {"input_sha256": source_hash, "alias": model, "model": MODELS[model], "direction": direction,
                "batch_size": args.batch, "device": args.device, "ids": [row["id"] for row in rows],
                "model_sha256": {p.name: digest(p) for p in sorted(snapshot.iterdir()) if p.is_file()},
                "optimized_sha256": {p.name: digest(p) for p in sorted(args.optimized.iterdir()) if p.is_file()}
                if args.optimized else None}
    if manifest_path.exists():
        if json.loads(manifest_path.read_bytes()) != json.loads(json.dumps(manifest)):
            raise ValueError("Inference checkpoint configuration changed")
    else:
        write_json(manifest_path, manifest)
    engine = None
    predictions = []
    for start in range(0, len(rows), args.batch):
        path = directory / f"batch-{start:05d}.json"
        subset = rows[start:start + args.batch]
        if path.exists():
            batch = json.loads(path.read_bytes())
            if [item["id"] for item in batch] != [item["id"] for item in subset]:
                raise ValueError("Completed batch does not match the frozen input")
        else:
            if engine is None:
                engine = Engine(model, direction, args.models, args.device, args.optimized)
                write_json(directory / "runtime.json", {"load_ms": engine.load_ms})
            started = time.perf_counter()
            hypotheses = engine.translate([r["source"] for r in subset])
            elapsed = (time.perf_counter() - started) * 1000
            batch = [{**r, "hypothesis": hyp, "batch_ms": elapsed, "batch_offset": i}
                     for i, (r, hyp) in enumerate(zip(subset, hypotheses, strict=True))]
            write_json(path, batch)
        predictions.extend(batch)
    result = directory / "predictions.json"
    write_json(result, predictions)
    report = {**summarize(predictions), "prediction_sha256": digest(result)}
    write_json(directory / "report.json", report)
    print(model, direction, len(rows), report["all"]["chrf_pp"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("research-data/final-wmt24"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--models", type=Path, default=Path("research-data/models"))
    parser.add_argument("--optimized", type=Path)
    parser.add_argument("--development", type=Path)
    parser.add_argument("--limit", type=int, default=128)
    parser.add_argument("--direction", choices=("en-hi", "en-de"), required=True)
    parser.add_argument("--model", choices=tuple(MODELS), required=True)
    parser.add_argument("--batch", type=int, default=64)
    parser.add_argument("--device", default="cuda", choices=("cuda", "cpu"))
    args = parser.parse_args()
    if args.batch < 1 or args.limit < 1:
        parser.error("Batch and development sample sizes must be positive")
    if args.model not in {f"marian-{args.direction[-2:]}", "nllb"} or (args.optimized and args.model != "nllb"):
        parser.error("Model does not support the selected inference profile")
    if args.development:
        rows = sample(read_split(args.development, args.direction, "dev"), args.limit)
        source_hash = digest(args.development)
    else:
        source = args.input / f"{args.direction}.json"
        dataset = json.loads((args.input / "dataset.json").read_bytes())
        source_hash = digest(source)
        if source_hash != dataset["directions"][args.direction]["sha256"]:
            raise ValueError("WMT24 prepared data do not match the manifest")
        rows = json.loads(source.read_bytes())
    generate(args.out, rows, args.model, args.direction, args, source_hash)


if __name__ == "__main__":
    main()
