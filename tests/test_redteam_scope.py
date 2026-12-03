"""Scope and audit enforcement for the rehearsal harness."""

import json

import pytest

from loom.redteam import recon
from loom.redteam.scope import AuditLog, Scope, ScopeError


def _scope(**overrides):
    data = {
        "name": "home-lab",
        "cidrs": ["192.168.99.0/24"],
        "acknowledged_by": "operator",
    }
    data.update(overrides)
    return Scope(**data)


def test_scope_requires_acknowledgement():
    with pytest.raises(ScopeError, match="acknowledged_by"):
        _scope(acknowledged_by="").validate()


def test_scope_rejects_public_ranges_by_default():
    with pytest.raises(ScopeError, match="not a private range"):
        _scope(cidrs=["8.8.8.0/24"]).validate()


def test_public_may_be_allowed_explicitly():
    _scope(cidrs=["8.8.8.0/24"], allow_public=True).validate()


def test_target_outside_scope_is_refused():
    scope = _scope()
    scope.validate()
    with pytest.raises(ScopeError, match="outside scope"):
        scope.require("192.168.1.10")


def test_public_target_is_refused_even_inside_listed_range():
    scope = _scope(cidrs=["8.8.8.0/24"], allow_public=False)
    with pytest.raises(ScopeError):
        scope.require("8.8.8.8")


def test_dry_run_never_opens_a_socket(monkeypatch, tmp_path):
    def fail(*args, **kwargs):
        raise AssertionError("socket must not be opened during a dry run")

    monkeypatch.setattr(recon.socket, "create_connection", fail)
    audit = AuditLog(path=tmp_path / "audit.jsonl", run_id="r1")

    plan = recon.scan(_scope(), ["192.168.99.10"], ports=[22, 80], dry_run=True, audit=audit)

    assert plan == [
        {"host": "192.168.99.10", "port": 22},
        {"host": "192.168.99.10", "port": 80},
    ]
    record = json.loads((tmp_path / "audit.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert record["event"] == "scan.planned"
    assert record["acknowledged_by"] == "operator"


def test_execute_probes_each_planned_port(monkeypatch, tmp_path):
    calls = []

    class FakeSocket:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def fake_create_connection(address, timeout=0):
        calls.append(address)
        return FakeSocket()

    monkeypatch.setattr(recon.socket, "create_connection", fake_create_connection)
    results = recon.scan(_scope(), ["192.168.99.10"], ports=[22, 443], dry_run=False, delay=0)

    assert calls == [("192.168.99.10", 22), ("192.168.99.10", 443)]
    assert all(item["open"] for item in results)


def test_out_of_scope_target_stops_before_any_probe(monkeypatch):
    monkeypatch.setattr(recon.socket, "create_connection", lambda *a, **k: pytest.fail("no probe"))
    with pytest.raises(ScopeError):
        recon.scan(_scope(), ["10.9.9.9"], dry_run=False, delay=0)
