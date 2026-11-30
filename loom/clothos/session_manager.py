"""
Backward-compatibility shim for ``loom.clothos.session_manager`` (`loom/clothos/session_manager.py`).

Canonical location: :mod:`loom.clothos.agent.session`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.agent.session import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.session_manager is deprecated; use loom.clothos.agent.session instead.",
    DeprecationWarning,
    stacklevel=2,
)
