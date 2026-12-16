import json

import pytest

from research.qe.data import group_rows, load_partition, prepare, Row
from research.qe.demo import create_demo


def test_document_and_source_links_propagate_to_holdout():
    first = Row("dev", "1", "1", "Room A", "पहला", 1.0, document_id="doc")
    second = Row("dev", "1", "2", "Room B", "दूसरा", -1.0, document_id="doc")
    heldout = Row("test", "1", "3", "  room   a ", "पहला", 1.0)
    dev, test = group_rows([first, second], [heldout])
    assert {row.group for row in dev} == {test[0].group}


def test_demo_split_groups_and_hashes(tmp_path):
    raw = tmp_path / "raw"
    create_demo(raw)
    prepared = tmp_path / "prepared"
    prepare(raw / "development.jsonl", raw / "test.jsonl", raw / "evidence.json", prepared)
    seen = set()
    for name in ("train", "validation", "calibration", "test"):
        partition = load_partition(prepared, name)
        groups = {row.group for row in partition}
        assert seen.isdisjoint(groups)
        seen |= groups
    evidence = json.loads((prepared / "manifest.json").read_text())["evidence"]
    assert evidence["scope"] == "synthetic_smoke"
    (prepared / "test.json").write_text("[]")
    with pytest.raises(ValueError, match="digest mismatch"):
        load_partition(prepared, "test")
