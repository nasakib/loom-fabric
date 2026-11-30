"""
Backward-compatibility shim for ``loom.clothos.terminal`` (`loom/clothos/terminal.py`).

Canonical location: :mod:`loom.clothos.agent.terminal`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.agent.terminal import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.terminal is deprecated; use loom.clothos.agent.terminal instead.",
    DeprecationWarning,
    stacklevel=2,
)
