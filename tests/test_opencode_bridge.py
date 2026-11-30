from pathlib import Path

from loom.clothos import opencode_bridge


def test_clothos_opencode_bare_prompt_uses_opencode_run(monkeypatch, tmp_path):
    called = {}

    def fake_which(name):
        return "C:\\opencode.ps1" if name == "opencode.ps1" else None

    def fake_run(argv, cwd, env, check):
        called["argv"] = argv
        called["cwd"] = cwd
        called["env"] = env
        called["check"] = check
        return type("Completed", (), {"returncode": 0})()

    monkeypatch.setattr(opencode_bridge.shutil, "which", fake_which)
    monkeypatch.setattr(opencode_bridge.subprocess, "run", fake_run)
    monkeypatch.setattr(opencode_bridge.sys, "argv", ["clothos-opencode", "fix this bug"])
    monkeypatch.setattr(opencode_bridge.Path, "cwd", lambda: tmp_path)

    assert opencode_bridge.main() == 0

    argv = called["argv"]
    # On POSIX, .ps1 shim is not specially wrapped; on Windows it is.
    if called["argv"][0] == "powershell":
        assert argv[1:4] == ["-NoProfile", "-ExecutionPolicy", "Bypass"]
        assert argv[4] == "-File"
        assert argv[5] == "C:\\opencode.ps1"
        assert argv[6:] == ["run", "fix this bug"]
    else:
        assert argv == ["C:\\opencode.ps1", "run", "fix this bug"]

    assert called["check"] is False
    assert called["cwd"] == str(tmp_path)
    assert "PYTHONHOME" not in called["env"]
    assert "PYTHONPATH" not in called["env"]
    assert "VIRTUAL_ENV" not in called["env"]
    assert called["env"]["PYTHONIOENCODING"] == "utf-8"


def test_explicit_opencode_subcommands_are_preserved(monkeypatch, tmp_path):
    called = {}

    monkeypatch.setattr(opencode_bridge.shutil, "which", lambda name: "/usr/bin/opencode" if name == "opencode" else None)
    monkeypatch.setattr(
        opencode_bridge.subprocess,
        "run",
        lambda argv, cwd, env, check: called.update(argv=argv) or type("Completed", (), {"returncode": 7})(),
    )
    monkeypatch.setattr(opencode_bridge.sys, "argv", ["clothos-opencode", "serve", "--port", "1234"])
    monkeypatch.setattr(opencode_bridge.Path, "cwd", lambda: Path(tmp_path))

    assert opencode_bridge.main() == 7
    assert called["argv"] == ["/usr/bin/opencode", "serve", "--port", "1234"]
