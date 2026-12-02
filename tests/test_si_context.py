"""Tests for the SI context store."""

from __future__ import annotations

from loom.context.store import MAX_CHAT, SIContextStore
from loom.fabric.state_store import SQLiteWALStateStore


def make_store(tmp_path):
    return SIContextStore(SQLiteWALStateStore(tmp_path / "state.db"))


def test_roundtrip_and_trim(tmp_path):
    store = make_store(tmp_path)
    workspace = tmp_path / "workspace"
    chat = [{"sender": "You", "text": f"m{i}", "time": "t", "channel": "user-consultation"} for i in range(100)]
    store.save(workspace, {"active_tab": "tab-research", "active_chapter": "discover", "task": "x", "chat": chat})
    loaded = store.load(workspace)
    assert loaded["active_tab"] == "tab-research"
    assert loaded["active_chapter"] == "discover"
    assert loaded["task"] == "x"
    assert len(loaded["chat"]) == MAX_CHAT
    assert loaded["chat"][-1]["text"] == "m99"


def test_clear(tmp_path):
    store = make_store(tmp_path)
    workspace = tmp_path / "workspace"
    store.save(workspace, {"task": "x", "chat": [{"sender": "You", "text": "hi"}]})
    store.clear(workspace)
    loaded = store.load(workspace)
    assert loaded["task"] == ""
    assert loaded["chat"] == []
