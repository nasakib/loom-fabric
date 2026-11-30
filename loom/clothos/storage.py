"""
Backward-compatibility shim for ``loom.clothos.storage`` (`loom/clothos/storage.py`).

Canonical location: :mod:`loom.clothos.kernel.storage`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.kernel.storage import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.storage is deprecated; use loom.clothos.kernel.storage instead.",
    DeprecationWarning,
    stacklevel=2,
)
