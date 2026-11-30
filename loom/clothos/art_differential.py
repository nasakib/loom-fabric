"""
Backward-compatibility shim for ``loom.clothos.art_differential`` (`loom/clothos/art_differential.py`).

Canonical location: :mod:`loom.clothos.art.differential`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.art.differential import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.art_differential is deprecated; use loom.clothos.art.differential instead.",
    DeprecationWarning,
    stacklevel=2,
)
