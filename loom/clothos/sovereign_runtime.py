"""
Backward-compatibility shim for ``loom.clothos.sovereign_runtime`` (`loom/clothos/sovereign_runtime.py`).

Canonical location: :mod:`loom.clothos.runtime.sovereign_runtime`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.runtime.sovereign_runtime import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.sovereign_runtime is deprecated; use loom.clothos.runtime.sovereign_runtime instead.",
    DeprecationWarning,
    stacklevel=2,
)
