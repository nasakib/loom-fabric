"""Tests for the workspace tool layer."""

from __future__ import annotations

import sys

import pytest

from loom.harness.tools import ToolError, WorkspaceTools


@pytest.fixture()
def tools(tmp_path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "mod.py").write_text("alpha\nbeta\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("# demo\n", encoding="utf-8")
    return WorkspaceTools(tmp_path)


def test_read_write_edit_roundtrip(tools, tmp_path):
    read = tools.read_file("pkg/mod.py")
    assert "alpha" in read.output

    tools.write_file("pkg/new.txt", "hello")
    assert (tmp_path / "pkg" / "new.txt").read_text(encoding="utf-8") == "hello"

    edit = tools.edit_file("pkg/new.txt", "hello", "world")
    assert edit.ok
    assert (tmp_path / "pkg" / "new.txt").read_text(encoding="utf-8") == "world"


def test_edit_requires_unique_match(tools):
    with pytest.raises(ToolError):
        tools.edit_file("pkg/mod.py", "\n", " ")


def test_path_jail_blocks_escape(tools):
    with pytest.raises(ToolError):
        tools.read_file("../../outside.txt")


def test_sensitive_files_are_denied(tools, tmp_path):
    (tmp_path / ".env").write_text("TOKEN=1", encoding="utf-8")
    with pytest.raises(ToolError):
        tools.read_file(".env")


def test_read_only_denies_writes(tmp_path):
    read_only = WorkspaceTools(tmp_path, permission="read-only")
    with pytest.raises(ToolError):
        read_only.write_file("x.txt", "nope")
    assert read_only.execute("write_file", {"path": "x.txt", "content": "no"}).startswith("ERROR:")


def test_grep_and_list(tools):
    result = tools.grep("beta", include="*.py")
    assert "mod.py" in result.output
    listing = tools.list_dir(".")
    assert "pkg/" in listing.output


def test_blocked_command(tools):
    result = tools.execute("run_command", {"command": "shutdown /s"})
    assert result.startswith("ERROR:")
    assert "blocked" in result.lower()


@pytest.mark.skipif(sys.platform != "win32", reason="uses PowerShell")
def test_command_runs_in_workspace(tools):
    result = tools.execute("run_command", {"command": "Get-Location | Select-Object -ExpandProperty Path"})
    assert "exit=0" in result
    assert str(tools.root).lower() in result.lower()


def test_unknown_tool_returns_error_string(tools):
    assert tools.execute("nope", {}).startswith("ERROR:")
