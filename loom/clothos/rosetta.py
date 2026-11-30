"""
Backward-compatibility shim for ``loom.clothos.rosetta`` (`loom/clothos/rosetta.py`).

Canonical location: :mod:`loom.clothos.kernel.rosetta`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.kernel.rosetta import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.rosetta is deprecated; use loom.clothos.kernel.rosetta instead.",
    DeprecationWarning,
    stacklevel=2,
)
