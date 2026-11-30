"""
Backward-compatibility shim for ``loom.clothos.input_bridge`` (`loom/clothos/input_bridge.py`).

Canonical location: :mod:`loom.clothos.agent.input_bridge`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.agent.input_bridge import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.input_bridge is deprecated; use loom.clothos.agent.input_bridge instead.",
    DeprecationWarning,
    stacklevel=2,
)
