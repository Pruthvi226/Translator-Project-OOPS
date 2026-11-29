"""Command-line entry point for offline quality estimation."""
import argparse
import json
from pathlib import Path

from .data import prepare
from .demo import create_demo


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo")
    demo.add_argument("output", type=Path)
    prep = commands.add_parser("prepare")
    prep.add_argument("development", type=Path)
    prep.add_argument("test", type=Path)
    prep.add_argument("evidence", type=Path)
    prep.add_argument("output", type=Path)
    fit = commands.add_parser("train")
    fit.add_argument("data", type=Path)
    fit.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.command == "demo":
        create_demo(args.output)
    elif args.command == "prepare":
        prepare(args.development, args.test, args.evidence, args.output)
    else:
        from .classical import train_classical
        train_classical(args.data, args.output)
        print(json.dumps(json.loads((args.output / "fit.json").read_text()), indent=2))


if __name__ == "__main__":
    main()
