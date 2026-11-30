"""
Backward-compatibility shim for ``loom.clothos.activity_tracker`` (`loom/clothos/activity_tracker.py`).

Canonical location: :mod:`loom.clothos.runtime.activity_tracker`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.runtime.activity_tracker import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.activity_tracker is deprecated; use loom.clothos.runtime.activity_tracker instead.",
    DeprecationWarning,
    stacklevel=2,
)
