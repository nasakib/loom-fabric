"""
Backward-compatibility shim for ``loom.clothos.storage_hierarchy`` (`loom/clothos/storage_hierarchy.py`).

Canonical location: :mod:`loom.clothos.kernel.storage_hierarchy`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.kernel.storage_hierarchy import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.storage_hierarchy is deprecated; use loom.clothos.kernel.storage_hierarchy instead.",
    DeprecationWarning,
    stacklevel=2,
)
