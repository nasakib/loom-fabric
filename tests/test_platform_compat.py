"""OS compatibility helpers used by the portable core."""

import os

import pytest

from loom import platform_compat


def test_no_window_kwargs_are_empty_off_windows(monkeypatch):
    monkeypatch.setattr(platform_compat, "is_windows", lambda: False)
    assert platform_compat.no_window_kwargs() == {}


def test_no_window_kwargs_use_creationflags_on_windows(monkeypatch):
    monkeypatch.setattr(platform_compat, "is_windows", lambda: True)
    assert "creationflags" in platform_compat.no_window_kwargs()


def test_posix_shell_uses_sh_without_login_shell(monkeypatch):
    monkeypatch.setattr(platform_compat, "is_windows", lambda: False)
    argv = platform_compat.shell_argv("printf ok")
    assert argv[-1] == "printf ok"
    from pathlib import Path

    assert Path(argv[0]).stem == "sh"
    assert "-c" in argv


def test_windows_shell_uses_available_powershell(monkeypatch):
    monkeypatch.setattr(platform_compat, "is_windows", lambda: True)
    monkeypatch.setattr(platform_compat.shutil, "which", lambda name: "pwsh.exe" if name == "pwsh" else None)
    argv = platform_compat.shell_argv("Write-Output ok")
    assert argv[:4] == ["pwsh.exe", "-NoProfile", "-NonInteractive", "-Command"]


def test_missing_windows_shell_has_actionable_error(monkeypatch):
    monkeypatch.setattr(platform_compat, "is_windows", lambda: True)
    monkeypatch.setattr(platform_compat.shutil, "which", lambda name: None)
    with pytest.raises(RuntimeError, match="PowerShell"):
        platform_compat.shell_argv("echo ok")


def test_detached_kwargs_match_the_os(monkeypatch):
    monkeypatch.setattr(platform_compat, "is_windows", lambda: False)
    assert platform_compat.detached_kwargs() == {"start_new_session": True}
    monkeypatch.setattr(platform_compat, "is_windows", lambda: True)
    assert "creationflags" in platform_compat.detached_kwargs()


def test_run_shell_round_trip():
    command = "Write-Output ok" if os.name == "nt" else "printf ok"
    result = platform_compat.run_shell(command, check=True)
    assert result.stdout.strip() == "ok"
