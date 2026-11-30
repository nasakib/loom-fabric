"""
Backward-compatibility shim for ``loom.clothos.shapeshift`` (`loom/clothos/shapeshift.py`).

Canonical location: :mod:`loom.clothos.kernel.shapeshift`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.kernel.shapeshift import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.shapeshift is deprecated; use loom.clothos.kernel.shapeshift instead.",
    DeprecationWarning,
    stacklevel=2,
)
