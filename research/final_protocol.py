"""Bind the external benchmark to a fixed public release and document grouping."""
import argparse
import json
import tarfile
import xml.etree.ElementTree as ET
from pathlib import Path

from research.multilingual import read_split
from research.qe.data import canonical, digest, write_json

WMT_SHA = "e3888e7ca723068d3439f97c952e60cdf10f3fe59990f9c11b0fe20107a7bb45"
DIRECTIONS = ("en-hi", "en-de")
MARGIN = 2.0
BUDGET = .75
GRID = [0, .10, .20, .25, .30, .40, .50, .60, .75, .90, 1]


def wmt_rows(archive, direction):
    with tarfile.open(archive, "r:gz") as release:
        with release.extractfile(f"xml/wmttest2024.{direction}.all.xml") as stream:
            tree = ET.parse(stream)
    rows = []
    for doc in tree.findall(".//doc"):
        reference = doc.find("ref[@translator='refA']")
        if reference is None:
            continue
        expected = {seg.attrib["id"]: "".join(seg.itertext()).strip() for seg in reference.findall(".//seg")}
        for seg in doc.findall("src//seg"):
            src = "".join(seg.itertext()).strip()
            ref = expected.pop(seg.attrib["id"])
            if not src or not ref:
                raise ValueError("Unexpected empty benchmark segment")
            rows.append({"id": f"{doc.attrib['id']}:{seg.attrib['id']}", "source": src, "reference": ref,
                         "group": doc.attrib["id"], "domain": doc.attrib.get("domain", "unknown")})
        if expected:
            raise ValueError("Unmatched reference segments")
    return rows


def prepare(wmt, flores, output):
    if digest(wmt) != WMT_SHA:
        raise ValueError("Unexpected WMT24 release bytes")
    output.mkdir(parents=True, exist_ok=True)
    manifest = {"corpus": "WMT24 General MT v1.1 refA", "archive_sha256": WMT_SHA,
                "reference": "refA", "non_inferiority_margin": MARGIN, "development_heavy_fraction": BUDGET,
                "primary": "en-hi frozen source-only versus standalone FP16 NLLB, mean segment chrF++",
                "directions": {}}
    for direction in DIRECTIONS:
        history = {canonical(row["source"]) for split in ("dev", "devtest")
                   for row in read_split(flores, direction, split)}
        raw = wmt_rows(wmt, direction)
        eligible = [row for row in raw if canonical(row["source"]) not in history]
        path = output / f"{direction}.json"
        write_json(path, eligible)
        if not eligible:
            raise ValueError(f"No eligible evaluation segments for {direction}")
        manifest["directions"][direction] = {"raw": len(raw), "count": len(eligible),
                                               "documents": len({r["group"] for r in eligible}),
                                               "sha256": digest(path)}
    write_json(output / "dataset.json", manifest)
    print(json.dumps(manifest, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wmt", type=Path, default=Path("research-data/wmt24/data_onlyxml.tar.gz"))
    parser.add_argument("--flores", type=Path, default=Path("research-data/flores200.tar.gz"))
    parser.add_argument("--output", type=Path, default=Path("research-data/final-wmt24"))
    args = parser.parse_args()
    prepare(args.wmt, args.flores, args.output)


if __name__ == "__main__":
    main()
