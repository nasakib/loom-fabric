"""
Backward-compatibility shim for ``loom.clothos.package_manager`` (`loom/clothos/package_manager.py`).

Canonical location: :mod:`loom.clothos.sdk.package_manager`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.sdk.package_manager import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.package_manager is deprecated; use loom.clothos.sdk.package_manager instead.",
    DeprecationWarning,
    stacklevel=2,
)
