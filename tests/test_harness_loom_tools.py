"""Tests for the Loom-specific harness tools."""

from __future__ import annotations

from loom.harness.loom_tools import register_loom_tools
from loom.harness.tools import WorkspaceTools


def test_registers_loom_tools(tmp_path):
    tools = WorkspaceTools(tmp_path)
    register_loom_tools(tools)
    names = {schema["function"]["name"] for schema in tools.schemas()}
    assert {"loom_gen_image", "loom_gen_video", "loom_jit", "loom_models", "loom_status"} <= names


def test_image_generation_writes_inside_workspace(tmp_path):
    tools = WorkspaceTools(tmp_path)
    register_loom_tools(tools)
    output = tools.execute("loom_gen_image", {"prompt": "a purple loom", "size": 64})
    assert "image:" in output
    files = list((tmp_path / "generated").glob("*.png"))
    assert files and files[0].stat().st_size > 500


def test_read_only_denies_generation(tmp_path):
    tools = WorkspaceTools(tmp_path, permission="read-only")
    register_loom_tools(tools)
    assert tools.execute("loom_gen_image", {"prompt": "x"}).startswith("ERROR:")


def test_status_reports_workspace(tmp_path):
    tools = WorkspaceTools(tmp_path)
    register_loom_tools(tools)
    output = tools.execute("loom_status", {})
    assert str(tmp_path) in output
    assert "permission:" in output
