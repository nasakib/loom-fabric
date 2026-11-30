"""
Backward-compatibility shim for ``loom.clothos.memory_continuum`` (`loom/clothos/memory_continuum.py`).

Canonical location: :mod:`loom.clothos.runtime.memory_continuum`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.runtime.memory_continuum import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.memory_continuum is deprecated; use loom.clothos.runtime.memory_continuum instead.",
    DeprecationWarning,
    stacklevel=2,
)
