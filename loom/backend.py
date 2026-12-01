"""Shared inference backend for Loom components.

The harness registry (~/.loom/harness.json) is the source of truth. The
harness can publish a resolved snapshot to ~/.loom/backend.json
(loomcode endpoint --write) for non-Python consumers such as shell scripts or
Node services.

Python callers use load_backend(), which prefers the live registry and only
falls back to the published snapshot when the harness cannot resolve one. That
keeps a switch in harness.json effective immediately instead of waiting for a
republished file.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

BACKEND_PATH = Path.home() / ".loom" / "backend.json"


def _published(path: Optional[Path]) -> Optional[Dict[str, Any]]:
    target = Path(path) if path is not None else BACKEND_PATH
    if not target.exists():
        return None
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except ValueError:
        return None
    if isinstance(data, dict) and data.get("base_url") and data.get("model"):
        return data
    return None


def load_backend(path: Optional[Path] = None, prefer_published: bool = False) -> Dict[str, Any]:
    """Returns the active backend: live registry first, published snapshot second."""
    if prefer_published:
        snapshot = _published(path)
        if snapshot is not None:
            return snapshot
    try:
        from loom.harness.endpoint import resolve_endpoint

        return resolve_endpoint().to_dict()
    except Exception:  # noqa: BLE001 - fall back to the published snapshot
        snapshot = _published(path)
        if snapshot is not None:
            return snapshot
        raise


def ollama_base_url(default: str = "http://127.0.0.1:11434", path: Optional[Path] = None) -> str:
    """Ollama URL when the active backend is Ollama, otherwise the caller's default."""
    try:
        backend = load_backend(path)
    except Exception:  # noqa: BLE001 - a broken registry must not break inference
        return default
    if backend.get("type") == "ollama" and backend.get("base_url"):
        return str(backend["base_url"])
    return default


def active_model(default: str = "", path: Optional[Path] = None) -> str:
    """Model id from the active backend, else the caller's default."""
    try:
        return str(load_backend(path).get("model") or default)
    except Exception:  # noqa: BLE001
        return default
