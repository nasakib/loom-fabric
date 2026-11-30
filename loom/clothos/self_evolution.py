"""
Backward-compatibility shim for ``loom.clothos.self_evolution`` (`loom/clothos/self_evolution.py`).

Canonical location: :mod:`loom.clothos.runtime.self_evolution`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.runtime.self_evolution import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.self_evolution is deprecated; use loom.clothos.runtime.self_evolution instead.",
    DeprecationWarning,
    stacklevel=2,
)
