"""
Backward-compatibility shim for ``loom.clothos.process_manager`` (`loom/clothos/process_manager.py`).

Canonical location: :mod:`loom.clothos.kernel.process_manager`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.kernel.process_manager import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.process_manager is deprecated; use loom.clothos.kernel.process_manager instead.",
    DeprecationWarning,
    stacklevel=2,
)
