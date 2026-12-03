"""Generated suites and IDS metrics."""

import json

import pytest

from loom.eval import generate, ids


def test_generation_is_deterministic():
    first = generate.generate("math", 20, seed=3)
    second = generate.generate("math", 20, seed=3)
    assert first == second


def test_generated_answers_are_computed_from_inputs():
    for row in generate.generate("math", 60, seed=11):
        prompt = row["prompt"]
        expected = float(row["expected"])
        if " * " in prompt:
            a, b = prompt.split("What is ")[1].split("?")[0].split(" * ")
            assert int(a) * int(b) == expected
        elif "%" in prompt:
            pct = int(prompt.split("What is ")[1].split("%")[0])
            total = int(prompt.split("of ")[1].split("?")[0])
            assert total * pct // 100 == expected


def test_firewall_cases_match_ip_arithmetic():
    import ipaddress

    for row in generate.generate("security", 40, seed=5):
        prompt = row["prompt"]
        network = ipaddress.ip_network(prompt.split("only from ")[1].split(". ")[0])
        address = ipaddress.ip_address(prompt.split("Is ")[1].split(" ")[0])
        inside = address in network
        assert (row["expected"] == "yes") is inside


def test_every_generated_case_scoring_a_perfect_answer_passes(tmp_path, monkeypatch):
    from loom.eval import scorers
    from loom.eval.runner import load_cases

    rows = generate.generate("instruction", 10) + generate.generate("format", 10)
    path = generate.write_jsonl(rows, tmp_path / "suite.jsonl")
    cases = load_cases(path)
    assert len(cases) == 20

    answers = {}
    for row in rows:
        if row["task"] == "instruction":
            answers[row["id"]] = row["expected"]
        else:
            keys = row["checks"][0]["fields"]
            answers[row["id"]] = json.dumps({key: "x" for key in keys})

    for case in cases:
        assert scorers.score_case(case, answers[case.id])[0] is True, case.id


def test_unknown_suite_is_rejected():
    with pytest.raises(ValueError):
        generate.generate("telepathy", 5)


def test_metrics_confusion_matrix():
    result = ids.evaluate(["attack", "attack", "normal", "normal"], ["attack", "normal", "attack", "normal"])
    assert (result["tp"], result["fn"], result["fp"], result["tn"]) == (1, 1, 1, 1)
    assert result["precision"] == 0.5 and result["recall"] == 0.5


def test_metrics_reject_mismatched_lengths():
    with pytest.raises(ValueError):
        ids.evaluate(["attack"], [])


def test_rule_baseline_catches_port_scans_and_ignores_normal_flows():
    assert ids.rule_baseline({"distinct_ports": 40, "packets": 100}) == "attack"
    assert ids.rule_baseline({"distinct_ports": 2, "packets": 100}) == "normal"


def test_run_reports_errors_for_misses():
    rows = [
        {"label": "attack", "features": {"distinct_ports": 50}},
        {"label": "normal", "features": {"distinct_ports": 1}},
    ]
    result = ids.run(rows, ids.rule_baseline)
    assert result["f1"] == 1.0
    assert result["errors"] == []
