"""Durable SI context per workspace.

Stores the active tab/chapter, current task, and a bounded chat transcript in
the existing SQLite WAL state store. This is deliberately small and boring:
continuity, not cognition.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from loom.fabric.state_store import SQLiteWALStateStore, state_store

MAX_CHAT = 40
MAX_TEXT = 4000
MAX_TASK = 2000


def _workspace_key(workspace: str | Path) -> str:
    resolved = str(Path(workspace).expanduser().resolve()).lower()
    return hashlib.sha256(resolved.encode("utf-8")).hexdigest()[:16]


def _clean_chat(items: Any) -> List[Dict[str, str]]:
    if not isinstance(items, list):
        return []
    cleaned: List[Dict[str, str]] = []
    for item in items[-MAX_CHAT:]:
        if not isinstance(item, dict):
            continue
        entry = {
            "sender": str(item.get("sender", ""))[:120],
            "text": str(item.get("text", ""))[:MAX_TEXT],
            "time": str(item.get("time", ""))[:40],
            "channel": str(item.get("channel", "user-consultation"))[:60],
            "color": str(item.get("color", "#38bdf8"))[:32],
            "bg": str(item.get("bg", "rgba(56,189,248,0.12)"))[:64],
        }
        if entry["text"]:
            cleaned.append(entry)
    return cleaned


class SIContextStore:
    def __init__(self, state: Optional[SQLiteWALStateStore] = None) -> None:
        self.state = state or state_store

    def _namespace(self, workspace: str | Path) -> str:
        return f"si_context:{_workspace_key(workspace)}"

    def load(self, workspace: str | Path) -> Dict[str, Any]:
        data = self.state.get_state(self._namespace(workspace), default={})
        if not isinstance(data, dict):
            return {}
        data["chat"] = _clean_chat(data.get("chat"))
        return data

    def save(self, workspace: str | Path, payload: Dict[str, Any]) -> Dict[str, Any]:
        context = {
            "workspace": str(Path(workspace).expanduser().resolve()),
            "active_tab": str(payload.get("active_tab", "tab-comm"))[:80],
            "active_chapter": str(payload.get("active_chapter", "intent"))[:40],
            "task": str(payload.get("task", ""))[:MAX_TASK],
            "chat": _clean_chat(payload.get("chat")),
            "updated": datetime.now(timezone.utc).isoformat(),
        }
        self.state.set_state(self._namespace(workspace), context)
        return context

    def clear(self, workspace: str | Path) -> None:
        self.state.set_state(
            self._namespace(workspace),
            {
                "workspace": str(Path(workspace).expanduser().resolve()),
                "active_tab": "tab-comm",
                "active_chapter": "intent",
                "task": "",
                "chat": [],
                "updated": datetime.now(timezone.utc).isoformat(),
            },
        )


si_context_store = SIContextStore()
