"""
Backward-compatibility shim for ``loom.clothos.dual_track_boot_builder`` (`loom/clothos/dual_track_boot_builder.py`).

Canonical location: :mod:`loom.clothos.boot.dual_track`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.boot.dual_track import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.dual_track_boot_builder is deprecated; use loom.clothos.boot.dual_track instead.",
    DeprecationWarning,
    stacklevel=2,
)
