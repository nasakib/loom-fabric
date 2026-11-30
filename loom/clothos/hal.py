"""
Backward-compatibility shim for ``loom.clothos.hal`` (`loom/clothos/hal.py`).

Canonical location: :mod:`loom.clothos.kernel.hal`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.kernel.hal import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.hal is deprecated; use loom.clothos.kernel.hal instead.",
    DeprecationWarning,
    stacklevel=2,
)
