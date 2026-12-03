"""Evaluation harness: scoring, execution, comparison."""

import json

import pytest

from loom.eval import runner, scorers
from loom.eval.runner import Case, compare, run_suite


def test_exact_is_whitespace_and_case_insensitive():
    case = Case(id="a", task="instruction", prompt="", expected="OK", checks=({"kind": "exact"},))
    assert scorers.score_case(case, "  ok \n")[0] is True
    assert scorers.score_case(case, "Okay")[0] is False


def test_unknown_check_fails_closed():
    case = Case(id="a", task="t", prompt="", expected="x", checks=({"kind": "telepathy"},))
    passed, detail = scorers.score_case(case, "x")
    assert passed is False
    assert "unknown check kind" in detail


def test_json_fields_rejects_invalid_or_incomplete_json():
    case = Case(id="j", task="format", prompt="", checks=({"kind": "json_fields", "fields": ["name", "port"]},))
    assert scorers.score_case(case, '{"name": "loom", "port": 8087}')[0] is True
    assert scorers.score_case(case, '{"name": "loom"}')[0] is False
    assert scorers.score_case(case, "not json")[0] is False


def test_numeric_close_reads_the_first_number():
    case = Case(id="n", task="math", prompt="", checks=({"kind": "numeric_close", "value": 391},))
    assert scorers.score_case(case, "The answer is 391.")[0] is True
    assert scorers.score_case(case, "392")[0] is False


def test_numeric_close_tolerates_thousands_separators():
    case = Case(id="n", task="math", prompt="", checks=({"kind": "numeric_close", "value": 60000},))
    assert scorers.score_case(case, "60,000 requests")[0] is True


def test_python_ast_requires_the_named_function():
    case = Case(id="c", task="code", prompt="", checks=({"kind": "python_ast", "function": "add"},))
    assert scorers.score_case(case, "def add(a, b):\n    return a + b\n")[0] is True
    assert scorers.score_case(case, "def subtract(a, b):\n    return a - b\n")[0] is False
    assert scorers.score_case(case, "def add(a, b)\n    return a + b\n")[0] is False


def test_fenced_answers_are_scored_on_content():
    case = Case(id="c", task="code", prompt="", checks=({"kind": "python_ast", "function": "add"},))
    fenced = "```python\ndef add(a, b):\n    return a + b\n```"
    assert scorers.score_case(case, fenced)[0] is True
    assert scorers.unfence(fenced).startswith("def add")


def test_no_fences_is_an_opt_in_obedience_check():
    strict = Case(id="f", task="format", prompt="", checks=({"kind": "no_fences"},))
    assert scorers.score_case(strict, '```json\n{"a": 1}\n```')[0] is False
    assert scorers.score_case(strict, '{"a": 1}')[0] is True


def test_contains_any_and_all():
    assert scorers.score_case(
        Case(id="x", task="t", prompt="", checks=({"kind": "contains_any", "values": ["deny", "block"]},)),
        "Default deny is safer.",
    )[0]
    assert not scorers.score_case(
        Case(id="x", task="t", prompt="", checks=({"kind": "contains_all", "values": ["deny", "log"]},)),
        "Default deny is safer.",
    )[0]


def test_run_suite_scores_and_aggregates_by_task():
    cases = [
        Case(id="1", task="instruction", prompt="a", expected="OK", checks=({"kind": "exact"},)),
        Case(id="2", task="math", prompt="b", checks=({"kind": "numeric_close", "value": 4},)),
    ]
    report = run_suite(cases, lambda prompt: "OK" if prompt == "a" else "4", model="fake", suite="demo")

    assert report["aggregate"]["n"] == 2
    assert report["aggregate"]["passed"] == 2
    assert report["aggregate"]["by_task"]["math"]["pass_rate"] == 1.0


def test_provider_errors_fail_the_case_not_the_suite():
    def explode(prompt):
        raise RuntimeError("connection refused")

    report = run_suite([Case(id="1", task="t", prompt="p", expected="x")], explode, model="m")
    assert report["aggregate"]["passed"] == 0
    assert "connection refused" in report["results"][0]["detail"]


def test_compare_reports_delta_and_refuses_tiny_samples():
    baseline = {"model": "a", "suite": "s", "aggregate": {"n": 5, "pass_rate": 0.4, "by_task": {"math": {"n": 5, "passed": 2, "pass_rate": 0.4}}}}
    candidate = {"model": "b", "suite": "s", "aggregate": {"n": 5, "pass_rate": 0.8, "by_task": {"math": {"n": 5, "passed": 4, "pass_rate": 0.8}}}}

    diff = compare(baseline, candidate)
    assert diff["by_task"]["math"]["delta"] == pytest.approx(0.4)
    assert diff["verdict"].startswith("inconclusive")


def test_load_cases_skips_comments_and_blank_lines(tmp_path):
    path = tmp_path / "suite.jsonl"
    path.write_text(
        '// a comment\n\n{"id": "1", "task": "t", "prompt": "p", "expected": "e"}\n',
        encoding="utf-8",
    )
    cases = runner.load_cases(path)
    assert len(cases) == 1
    assert cases[0].checks == ({"kind": "exact"},)
