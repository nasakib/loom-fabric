"""
Backward-compatibility shim for ``loom.clothos.terminal_task_engine`` (`loom/clothos/terminal_task_engine.py`).

Canonical location: :mod:`loom.clothos.agent.terminal_engine`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.agent.terminal_engine import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.terminal_task_engine is deprecated; use loom.clothos.agent.terminal_engine instead.",
    DeprecationWarning,
    stacklevel=2,
)
