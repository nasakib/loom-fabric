"""Headless smoke test for the Textual TUI."""

from __future__ import annotations

import pytest
from textual.widgets import Input

from loom.harness.config import HarnessConfig
from loom.harness.session import SessionStore
from loom.harness.tui import LoomTUI


@pytest.mark.asyncio
async def test_tui_boots_and_accepts_input(tmp_path):
    config = HarnessConfig(workspace=tmp_path)
    store = SessionStore(tmp_path / "sessions")
    session = store.create(model=config.model, workspace=tmp_path)
    app = LoomTUI(config, session, store)
    async with app.run_test() as pilot:
        prompt = app.query_one("#prompt", Input)
        assert prompt is not None
        await pilot.press("h", "i")
        assert prompt.value == "hi"
