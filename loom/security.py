"""Central resolver for the ClothOS fabric master token.

The token authenticates the local unified master/gateway.  It is deliberately
**never committed**: public repositories cannot keep shared secrets, and the
previous hard-coded value must be treated as compromised.

Resolution order:

1. ``LOOM_MASTER_TOKEN`` environment variable
2. ``.loom_master_token`` at the repository root (gitignored)
3. ``~/.loom/master_token`` (gitignored)

Returns an empty string when nothing is configured so callers can fail closed.
"""
from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

_CANDIDATES = (
    REPO_ROOT / ".loom_master_token",
    Path.home() / ".loom" / "master_token",
)


def get_master_token() -> str:
    """Return the configured fabric token, or an empty string."""
    env_value = os.environ.get("LOOM_MASTER_TOKEN", "").strip()
    if env_value:
        return env_value
    for candidate in _CANDIDATES:
        try:
            if candidate.is_file():
                value = candidate.read_text(encoding="utf-8").strip()
                if value:
                    return value
        except OSError:
            continue
    return ""
