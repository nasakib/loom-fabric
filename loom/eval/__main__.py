"""Command line entry point for evaluations.

    python -m loom.eval run --suite evals/example.jsonl --model qwen2.5:7b
    python -m loom.eval run --suite evals/example.jsonl --baseline report.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from loom.eval.providers import ollama_native, openai_compatible
from loom.eval.runner import compare, load_cases, run_suite


def _completer(args: argparse.Namespace):
    if args.provider == "ollama":
        return ollama_native(args.base_url or "http://127.0.0.1:11434", args.model, args.timeout)
    return openai_compatible(args.base_url or "http://127.0.0.1:8087/v1", args.model, args.timeout)


def _print_report(report: dict) -> None:
    aggregate = report["aggregate"]
    print(f"{report.get('suite') or 'suite'} · {report.get('model') or 'model'}")
    print(f"  {aggregate['passed']}/{aggregate['n']} passed ({aggregate['pass_rate']:.0%}), "
          f"mean {aggregate['mean_latency_ms']:.0f} ms")
    for task, bucket in sorted(aggregate["by_task"].items()):
        print(f"  {task:<14} {bucket['passed']}/{bucket['n']} ({bucket['pass_rate']:.0%})")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="loom.eval", description=__doc__)
    sub = parser.add_subparsers(dest="command")

    run_cmd = sub.add_parser("run", help="run a suite against one model")
    run_cmd.add_argument("--suite", required=True)
    run_cmd.add_argument("--model", required=True)
    run_cmd.add_argument("--provider", choices=("openai", "ollama"), default="openai")
    run_cmd.add_argument("--base-url", default="")
    run_cmd.add_argument("--limit", type=int, default=0)
    run_cmd.add_argument("--timeout", type=float, default=120.0)
    run_cmd.add_argument("--out", default="")
    run_cmd.add_argument("--baseline", default="", help="compare against an earlier report")

    gen_cmd = sub.add_parser("generate", help="write a deterministic suite")
    gen_cmd.add_argument("--suite", required=True)
    gen_cmd.add_argument("--count", type=int, default=100)
    gen_cmd.add_argument("--seed", type=int, default=7)
    gen_cmd.add_argument("--out", required=True)

    args = parser.parse_args(argv)
    if args.command == "generate":
        from loom.eval.generate import generate, write_jsonl

        rows = generate(args.suite, args.count, seed=args.seed)
        path = write_jsonl(rows, args.out)
        print(f"{len(rows)} cases written to {path}")
        return 0

    if args.command != "run":
        parser.print_help()
        return 2

    cases = load_cases(args.suite)
    report = run_suite(
        cases,
        _completer(args),
        model=args.model,
        suite=Path(args.suite).stem,
        limit=args.limit or None,
    )
    _print_report(report)

    if args.out:
        Path(args.out).write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"report: {args.out}")

    if args.baseline:
        baseline = json.loads(Path(args.baseline).read_text(encoding="utf-8-sig"))
        diff = compare(baseline, report)
        print(json.dumps(diff, indent=2))
        print(diff["verdict"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
