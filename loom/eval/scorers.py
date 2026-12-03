"""Deterministic scorers for evaluation cases.

A case carries a list of checks; all must pass. Unknown check kinds fail closed so
a typo in a suite never silently becomes a pass.
"""

from __future__ import annotations

import ast
import json
import re
from typing import Any, Dict, List, Sequence, Tuple

Check = Dict[str, Any]

_FENCE = re.compile(r"^\s*```[A-Za-z0-9_+.-]*\s*\n(.*?)\n?```\s*$", re.DOTALL)


def unfence(text: str) -> str:
    """Strips a single surrounding markdown code fence.

    Models wrap answers in fences almost universally. Scoring capability means
    ignoring that; obedience is a separate, opt-in check (``no_fences``).
    """
    match = _FENCE.match(text or "")
    return match.group(1).strip() if match else (text or "")


def _norm(value: Any) -> str:
    return " ".join(str(value).lower().split())


def _check(kind: str, check: Check, output: str, expected: Any) -> Tuple[bool, str]:
    if kind == "exact":
        wanted = _norm(check.get("value", expected))
        return _norm(output) == wanted, f"expected {wanted!r}"

    if kind == "contains_all":
        wanted: Sequence[str] = check.get("values") or [expected]
        missing = [value for value in wanted if _norm(value) not in _norm(output)]
        return not missing, f"missing {missing}"

    if kind == "contains_any":
        wanted = check.get("values") or [expected]
        hit = [value for value in wanted if _norm(value) in _norm(output)]
        return bool(hit), f"none of {wanted} present"

    if kind == "regex":
        pattern = str(check.get("pattern", ""))
        match = re.search(pattern, output, re.IGNORECASE | re.MULTILINE)
        return bool(match), f"pattern {pattern!r} not matched"

    if kind == "json_fields":
        try:
            payload = json.loads(output)
        except ValueError as exc:
            return False, f"invalid json: {exc}"
        if not isinstance(payload, dict):
            return False, "json is not an object"
        missing = [key for key in check.get("fields", []) if key not in payload]
        return not missing, f"missing keys {missing}"

    if kind == "numeric_close":
        cleaned = (output or "").replace(",", "")
        numbers = re.findall(r"-?\d+(?:\.\d+)?", cleaned)
        if not numbers:
            return False, "no number in output"
        target = float(check.get("value", expected))
        tolerance = float(check.get("tolerance", 1e-6))
        got = float(numbers[0])
        return abs(got - target) <= tolerance, f"got {got}, expected {target}"

    if kind == "python_ast":
        try:
            tree = ast.parse(output)
        except SyntaxError as exc:
            return False, f"syntax error: {exc.msg}"
        functions = [
            node.name for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        wanted = check.get("function")
        if wanted and wanted not in functions:
            return False, f"function {wanted} not defined"
        return True, "parses"

    return False, f"unknown check kind {kind!r}"


def score_case(case: Any, output: str) -> Tuple[bool, str]:
    """Runs every check on a case; returns (passed, first failure detail)."""
    expected = getattr(case, "expected", "")
    checks: List[Check] = list(getattr(case, "checks", []) or [{"kind": "exact"}])
    body = unfence(output or "")
    for check in checks:
        kind = str(check.get("kind", ""))
        if kind == "no_fences":
            if "```" in (output or ""):
                return False, "output contains a code fence"
            continue
        passed, detail = _check(kind, check, body, expected)
        if not passed:
            return False, detail
    return True, "ok"
