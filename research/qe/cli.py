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
    adapter = commands.add_parser("adapt-indicqe")
    adapter.add_argument("raw", type=Path)
    adapter.add_argument("output", type=Path)
    prep = commands.add_parser("prepare")
    prep.add_argument("development", type=Path)
    prep.add_argument("test", type=Path)
    prep.add_argument("evidence", type=Path)
    prep.add_argument("output", type=Path)
    fit = commands.add_parser("train")
    fit.add_argument("data", type=Path)
    fit.add_argument("output", type=Path)
    neural = commands.add_parser("train-neural")
    neural.add_argument("data", type=Path)
    neural.add_argument("output", type=Path)
    neural.add_argument("--seed", type=int, default=17)
    neural.add_argument("--epochs", type=int, default=5)
    neural.add_argument("--microbatch", type=int, default=8)
    neural.add_argument("--accumulation", type=int, default=4)
    neural.add_argument("--layers", type=int, choices=(0, 2, 4), default=2)
    neural.add_argument("--checkpoint", default="FacebookAI/xlm-roberta-base")
    neural.add_argument("--revision")
    neural.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    neural.add_argument("--resume", action="store_true")
    neural.add_argument("--stop-after-epoch", type=int)
    for name in ("freeze", "evaluate"):
        report = commands.add_parser(name)
        for field in ("data", "classical", "neural"):
            report.add_argument(field, type=Path)
        if name == "evaluate":
            report.add_argument("frozen", type=Path)
            report.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
        report.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.command == "demo":
        create_demo(args.output)
    elif args.command == "adapt-indicqe":
        from .indicqe import convert
        convert(args.raw, args.output)
    elif args.command == "prepare":
        prepare(args.development, args.test, args.evidence, args.output)
    elif args.command == "train-neural":
        from .neural import train_neural
        options = vars(args).copy()
        del options["command"]
        train_neural(**options)
    elif args.command in ("freeze", "evaluate"):
        from .evaluate import evaluate, freeze
        options = vars(args).copy()
        command = options.pop("command")
        (freeze if command == "freeze" else evaluate)(**options)
    else:
        from .classical import train_classical
        train_classical(args.data, args.output)
        print(json.dumps(json.loads((args.output / "fit.json").read_bytes()), indent=2))


if __name__ == "__main__":
    main()
