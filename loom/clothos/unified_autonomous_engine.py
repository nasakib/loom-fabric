"""
Backward-compatibility shim for ``loom.clothos.unified_autonomous_engine`` (`loom/clothos/unified_autonomous_engine.py`).

Canonical location: :mod:`loom.clothos.runtime.unified_autonomous`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.runtime.unified_autonomous import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.unified_autonomous_engine is deprecated; use loom.clothos.runtime.unified_autonomous instead.",
    DeprecationWarning,
    stacklevel=2,
)
