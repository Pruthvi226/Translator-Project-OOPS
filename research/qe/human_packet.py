"""Produce a blinded paired review packet and separate private assignment key."""
import argparse
import json
import random
from pathlib import Path

from .data import canonical, write_json


def prepare_pairs(pairs, seed):
    rng = random.Random(seed)
    seen_ids, seen_sources = set(), set()
    prepared = []
    for pair in pairs:
        item, source = pair["id"], pair["source"]
        candidates = pair["candidates"]
        source_key = canonical(source)
        if (not item or not source_key or item in seen_ids or source_key in seen_sources or len(candidates) != 2
                or any(not entry["text"].strip() or not entry["provider"] for entry in candidates)
                or candidates[0]["provider"] == candidates[1]["provider"]):
            raise ValueError("Require unique sources and two versions from distinct providers")
        seen_ids.add(item)
        seen_sources.add(source_key)
        prepared.append(pair)
    if not prepared:
        raise ValueError("No reviewable pairs")
    rng.shuffle(prepared)
    packet, key = [], []
    for index, pair in enumerate(prepared, 1):
        candidates = list(pair["candidates"])
        rng.shuffle(candidates)
        row = {"item": index, "source": pair["source"], "candidates": {}}
        assignment = {"item": index, "source_id": pair["id"], "providers": {}}
        for label, candidate in zip(("A", "B"), candidates):
            row["candidates"][label] = candidate["text"]
            assignment["providers"][label] = candidate["provider"]
        if context := pair.get("context"):
            row["context"] = context
        packet.append(row)
        key.append(assignment)
    return packet, key


def prepare_file(source, output, seed):
    packet, key = prepare_pairs(json.loads(source.read_bytes()), seed)
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    write_json(output / "reviewer-packet.json", packet)
    write_json(output / "private-assignment-key.json", key)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, default=17)
    prepare_file(**vars(parser.parse_args()))
