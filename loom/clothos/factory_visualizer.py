"""
Backward-compatibility shim for ``loom.clothos.factory_visualizer`` (`loom/clothos/factory_visualizer.py`).

Canonical location: :mod:`loom.clothos.art.visualizer`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.art.visualizer import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.factory_visualizer is deprecated; use loom.clothos.art.visualizer instead.",
    DeprecationWarning,
    stacklevel=2,
)
