"""
Backward-compatibility shim for ``loom.clothos.opencode_bridge`` (`loom/clothos/opencode_bridge.py`).

Canonical location: :mod:`loom.clothos.agent.opencode_bridge`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.agent.opencode_bridge import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.opencode_bridge is deprecated; use loom.clothos.agent.opencode_bridge instead.",
    DeprecationWarning,
    stacklevel=2,
)
