"""Suite loading, execution and comparison.

A report is a plain dict so it can be committed, diffed or pasted into a review:

    {"suite": ..., "model": ..., "generated_at": ..., "results": [...],
     "aggregate": {"n": int, "passed": int, "pass_rate": float, "by_task": {...}}}
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence

from loom.eval.scorers import score_case


@dataclass(frozen=True)
class Case:
    id: str
    task: str
    prompt: str
    expected: str = ""
    checks: Sequence[Dict[str, Any]] = field(default_factory=tuple)


def load_cases(path: str | Path) -> List[Case]:
    cases: List[Case] = []
    for line_number, line in enumerate(Path(path).read_text(encoding="utf-8-sig").splitlines(), start=1):
        if not line.strip() or line.lstrip().startswith("//"):
            continue
        try:
            row = json.loads(line)
        except ValueError as exc:
            raise ValueError(f"{path}:{line_number}: {exc}") from exc
        cases.append(
            Case(
                id=str(row.get("id") or f"{path}:{line_number}"),
                task=str(row.get("task") or "general"),
                prompt=str(row["prompt"]),
                expected=str(row.get("expected", "")),
                checks=tuple(row.get("checks") or ({"kind": "exact"},)),
            )
        )
    return cases


def run_suite(
    cases: Iterable[Case],
    complete: Callable[[str], str],
    model: str = "",
    suite: str = "",
    limit: Optional[int] = None,
) -> Dict[str, Any]:
    """Runs each case through ``complete`` and scores the output."""
    selected = list(cases)
    if limit:
        selected = selected[:limit]

    results: List[Dict[str, Any]] = []
    for case in selected:
        started = time.perf_counter()
        error = ""
        output = ""
        try:
            output = complete(case.prompt) or ""
        except Exception as exc:  # a provider failure is a failed case, not a crash
            error = f"{type(exc).__name__}: {exc}"
        passed, detail = score_case(case, output)
        results.append(
            {
                "id": case.id,
                "task": case.task,
                "passed": passed and not error,
                "detail": error or detail,
                "latency_ms": round((time.perf_counter() - started) * 1000, 1),
                "output": output[:400],
            }
        )

    return {
        "suite": suite,
        "model": model,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "results": results,
        "aggregate": _aggregate(results),
    }


def _aggregate(results: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    total = len(results)
    passed = sum(1 for row in results if row["passed"])
    by_task: Dict[str, Dict[str, Any]] = {}
    for row in results:
        bucket = by_task.setdefault(row["task"], {"n": 0, "passed": 0})
        bucket["n"] += 1
        bucket["passed"] += 1 if row["passed"] else 0
    for bucket in by_task.values():
        bucket["pass_rate"] = round(bucket["passed"] / bucket["n"], 4) if bucket["n"] else 0.0
    return {
        "n": total,
        "passed": passed,
        "pass_rate": round(passed / total, 4) if total else 0.0,
        "by_task": by_task,
        "mean_latency_ms": round(sum(r["latency_ms"] for r in results) / total, 1) if total else 0.0,
    }


def compare(baseline: Dict[str, Any], candidate: Dict[str, Any]) -> Dict[str, Any]:
    """Per-task delta between two reports of the same suite.

    Reports ``n`` alongside every delta: a change on five cases is noise unless it
    is large enough to survive a hundred.
    """
    base_tasks = (baseline.get("aggregate") or {}).get("by_task", {})
    cand_tasks = (candidate.get("aggregate") or {}).get("by_task", {})
    deltas: Dict[str, Any] = {}
    for task in sorted(set(base_tasks) | set(cand_tasks)):
        before = base_tasks.get(task, {"n": 0, "pass_rate": 0.0})
        after = cand_tasks.get(task, {"n": 0, "pass_rate": 0.0})
        deltas[task] = {
            "n": after.get("n", 0),
            "before": before.get("pass_rate", 0.0),
            "after": after.get("pass_rate", 0.0),
            "delta": round(after.get("pass_rate", 0.0) - before.get("pass_rate", 0.0), 4),
        }
    return {
        "suite": candidate.get("suite") or baseline.get("suite"),
        "baseline": baseline.get("model"),
        "candidate": candidate.get("model"),
        "overall": {
            "before": (baseline.get("aggregate") or {}).get("pass_rate", 0.0),
            "after": (candidate.get("aggregate") or {}).get("pass_rate", 0.0),
            "n": (candidate.get("aggregate") or {}).get("n", 0),
        },
        "by_task": deltas,
        "verdict": _verdict(baseline, candidate),
    }


def _verdict(baseline: Dict[str, Any], candidate: Dict[str, Any]) -> str:
    before = (baseline.get("aggregate") or {}).get("pass_rate", 0.0)
    after = (candidate.get("aggregate") or {}).get("pass_rate", 0.0)
    n = (candidate.get("aggregate") or {}).get("n", 0)
    if n < 30:
        return "inconclusive: fewer than 30 cases; treat the delta as a hint, not a result"
    if after - before > 0.02:
        return "candidate is better on this suite"
    if before - after > 0.02:
        return "candidate is worse on this suite"
    return "no meaningful change on this suite"
