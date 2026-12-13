"""Prepare canonical QE records with auditable group separation."""
import hashlib
import json
import random
import re
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path

DIRECTION = "en-hi"
SEED = 17


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def canonical(text):
    return " ".join(unicodedata.normalize("NFC", text).split()).casefold()


def write_json(path, value):
    path = Path(path)
    temp = path.with_suffix(path.suffix + ".partial")
    with temp.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, sort_keys=True, allow_nan=False)
        stream.write("\n")
    temp.replace(path)


@dataclass(frozen=True)
class Row:
    dataset_id: str
    revision: str
    row_id: str
    source: str
    hypothesis: str
    score_std: float
    direction: str = DIRECTION
    document_id: str = ""
    system_id: str = ""
    group: str = ""
    domain: str = ""
    label_provenance: str = ""
    annotator_count: int | None = None
    label_conflict: bool | None = None

    def __post_init__(self):
        for key in ("dataset_id", "revision", "row_id", "source", "hypothesis"):
            value = getattr(self, key)
            if not isinstance(value, str) or not canonical(value):
                raise ValueError(f"Invalid {key}")
        if self.direction != DIRECTION:
            raise ValueError("Unsupported direction")
        if (type(self.score_std) not in (float, int)
                or not -100 <= self.score_std <= 100):
            raise ValueError("Invalid standardized DA")

    @property
    def label(self):
        return int(self.score_std < -0.5)


def read_raw(path):
    rows, rejected = [], []
    with Path(path).open("rb") as stream:
        for index, line in enumerate(stream, 1):
            try:
                raw = json.loads(line)
                if not isinstance(raw, dict):
                    raise ValueError("Record must be an object")
                if raw.get("group"):
                    raise ValueError("Group is assigned by preparation")
                row = Row(**raw)
                if not isinstance(row.document_id, str) or not isinstance(row.system_id, str):
                    raise ValueError("Invalid document or system identifier")
            except (ValueError, TypeError):
                rejected.append(index)
            else:
                rows.append(row)
    return rows, rejected


def group_rows(development, test):
    """Union exact normalized sources and document-level links across all candidates."""
    parents = {}
    documents = {}
    examples = {}
    signatures = {}

    def root(key):
        while parents[key] != key:
            parents[key] = parents[parents[key]]
            key = parents[key]
        return key

    def union(left, right):
        a, b = sorted((root(left), root(right)))
        parents[b] = a

    for row in development + test:
        key = canonical(row.source)
        parents.setdefault(key, key)
        row_key = (row.dataset_id, row.revision, row.row_id)
        if row_key in examples:
            raise ValueError("Repeated dataset/revision/row identifier")
        examples[row_key] = row
        if row.document_id:
            doc_key = (row.dataset_id, row.document_id)
            previous = documents.setdefault(doc_key, key)
            union(previous, key)

    # Group one-token edits in longer sources with mostly identical lexical content.
    for key in parents:
        tokens = tuple(re.findall(r"\w+", key))
        if not 8 <= len(tokens) <= 96:
            continue
        for signature in (tokens, *(tokens[:i] + tokens[i + 1:] for i in range(len(tokens)))):
            if signature in signatures:
                union(signatures[signature], key)
            else:
                signatures[signature] = key

    def assign(rows):
        seen = {}
        for row in rows:
            key = (row.dataset_id, canonical(row.source), canonical(row.hypothesis), row.system_id)
            if key in seen:
                if seen[key] != row.score_std:
                    raise ValueError("Duplicate candidates have different scores; resolve upstream")
                continue
            seen[key] = row.score_std
            group = hashlib.sha256(root(canonical(row.source)).encode()).hexdigest()
            yield Row(**(asdict(row) | {"group": group}))

    return list(assign(development)), list(assign(test))


def prepare(development, test, evidence, output):
    evidence = json.loads(Path(evidence).read_bytes())
    if not isinstance(evidence, dict):
        raise ValueError("Evidence must be a JSON object")
    for key in ("permission", "score_definition", "provenance"):
        if not isinstance(evidence.get(key), str) or not evidence[key].strip():
            raise ValueError(f"Missing documented {key}")
    if evidence.get("scope") not in ("synthetic_smoke", "licensed_research"):
        raise ValueError("Specify fixture or licensed research scope")
    hashes = {name: digest(path) for name, path in (("development", development), ("test", test))}
    if evidence.get("input_sha256") != hashes:
        raise ValueError("Evidence must bind the exact input SHA-256 hashes")
    before, rejects_dev = read_raw(development)
    after, rejects_test = read_raw(test)
    dev, heldout = group_rows(before, after)
    test_groups = {row.group for row in heldout}
    groups = sorted({row.group for row in dev} - test_groups)
    random.Random(SEED).shuffle(groups)
    if len(groups) < 10 or not heldout:
        raise ValueError("Need at least ten eligible development groups and a distinct test set")
    fit_end = len(groups) * 70 // 100
    valid_end = len(groups) * 85 // 100
    assignment = {key: name for name, keys in (
        ("train", groups[:fit_end]), ("validation", groups[fit_end:valid_end]),
        ("calibration", groups[valid_end:])) for key in keys}
    partitions = {name: [] for name in ("train", "validation", "calibration", "test")}
    partitions["test"] = heldout
    for row in dev:
        if row.group in assignment:
            partitions[assignment[row.group]].append(row)
    for name in ("train", "validation", "calibration"):
        if {row.label for row in partitions[name]} != {0, 1}:
            raise ValueError(f"{name} requires both labels; review development group coverage")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    files = {}
    for name, rows in partitions.items():
        path = output / f"{name}.json"
        write_json(path, [asdict(row) for row in rows])
        files[name] = {"sha256": digest(path), "rows": len(rows),
                       "groups": len({row.group for row in rows})}
    write_json(output / "manifest.json", {
        "schema": 1, "seed": SEED, "evidence": evidence, "partitions": files,
        "rejected_line_numbers": {"development": rejects_dev, "test": rejects_test},
        "development_rows_excluded_for_overlap": sum(row.group in test_groups for row in dev),
        "duplicate_rows": len(before) + len(after) - len(dev) - len(heldout),
    })


def load_partition(path, name):
    if name not in ("train", "validation", "calibration", "test"):
        raise ValueError("Unknown partition")
    path = Path(path)
    manifest = json.loads((path / "manifest.json").read_bytes())
    partition = path / f"{name}.json"
    expected = manifest["partitions"][name]["sha256"]
    if not re.fullmatch("[0-9a-f]{64}", expected) or digest(partition) != expected:
        raise ValueError(f"Partition digest mismatch: {name}")
    return [Row(**row) for row in json.loads(partition.read_bytes())]
