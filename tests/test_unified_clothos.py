from loom.clothos import unified


def test_clothos_unified_starts_clothos_loom_then_opencode(monkeypatch, tmp_path):
    called = {}

    def fake_start_clothos_loom():
        called["started"] = True
        return 0

    def fake_run_opencode(args, *, workspace=None):
        called["args"] = list(args)
        called["workspace"] = workspace
        return 0

    monkeypatch.setattr(unified, "start_clothos_loom", fake_start_clothos_loom)
    monkeypatch.setattr(unified, "run_opencode", fake_run_opencode)
    monkeypatch.setattr(unified.Path, "cwd", lambda: tmp_path)
    monkeypatch.setattr(unified.sys, "argv", ["clothos-unified", "run", "fix this bug"])

    assert unified.main() == 0
    assert called["started"] is True
    assert called["args"] == ["run", "fix this bug"]
    assert called["workspace"] == tmp_path
