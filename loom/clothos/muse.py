"""
Backward-compatibility shim for ``loom.clothos.muse`` (`loom/clothos/muse.py`).

Canonical location: :mod:`loom.clothos.personas.muse`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.personas.muse import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.muse is deprecated; use loom.clothos.personas.muse instead.",
    DeprecationWarning,
    stacklevel=2,
)
