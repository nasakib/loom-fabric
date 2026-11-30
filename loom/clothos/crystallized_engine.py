"""
Backward-compatibility shim for ``loom.clothos.crystallized_engine`` (`loom/clothos/crystallized_engine.py`).

Canonical location: :mod:`loom.clothos.runtime.crystallized`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.runtime.crystallized import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.crystallized_engine is deprecated; use loom.clothos.runtime.crystallized instead.",
    DeprecationWarning,
    stacklevel=2,
)
