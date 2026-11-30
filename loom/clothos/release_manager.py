"""
Backward-compatibility shim for ``loom.clothos.release_manager`` (`loom/clothos/release_manager.py`).

Canonical location: :mod:`loom.clothos.runtime.release_manager`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.runtime.release_manager import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.release_manager is deprecated; use loom.clothos.runtime.release_manager instead.",
    DeprecationWarning,
    stacklevel=2,
)
