"""Rehearsal harness for testing networks you operate.

    python -m loom.redteam scan --scope lab.json --targets 192.168.99.10 --ports 22,80

Dry run unless ``--execute`` is passed. Every run writes an audit log under
``$LOOM_HOME/redteam``. This module is intentionally not registered as an agent
tool and is never imported by the gateway or the model loop.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from loom.paths import state_path
from loom.redteam.recon import DEFAULT_PORTS, scan
from loom.redteam.scope import AuditLog, Scope, ScopeError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="loom.redteam", description=__doc__)
    sub = parser.add_subparsers(dest="command")

    scan_cmd = sub.add_parser("scan", help="TCP connect scan within an acknowledged scope")
    scan_cmd.add_argument("--scope", required=True, help="path to scope.json")
    scan_cmd.add_argument("--targets", required=True, help="comma-separated IPs")
    scan_cmd.add_argument("--ports", default=",".join(str(p) for p in DEFAULT_PORTS))
    scan_cmd.add_argument("--execute", action="store_true", help="actually open sockets")
    scan_cmd.add_argument("--delay", type=float, default=0.05, help="seconds between probes")

    args = parser.parse_args(argv)
    if args.command != "scan":
        parser.print_help()
        return 2

    try:
        scope = Scope.load(args.scope)
        scope.validate()
    except (OSError, ValueError, ScopeError) as exc:
        print(f"scope error: {exc}", file=sys.stderr)
        return 2

    ports = [int(part) for part in args.ports.split(",") if part.strip()]
    targets = [part.strip() for part in args.targets.split(",") if part.strip()]
    run_id = time.strftime("%Y%m%d-%H%M%S")
    audit = AuditLog(path=state_path("redteam", f"{run_id}.jsonl"), run_id=run_id)

    try:
        results = scan(scope, targets, ports, dry_run=not args.execute, audit=audit)
    except ScopeError as exc:
        print(f"out of scope: {exc}", file=sys.stderr)
        audit.record("scan.refused", reason=str(exc))
        return 3

    print(json.dumps({"run_id": run_id, "audit": str(audit.path), "results": results}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
