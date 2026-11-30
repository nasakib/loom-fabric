"""
Backward-compatibility shim for ``loom.clothos.theme`` (`loom/clothos/theme.py`).

Canonical location: :mod:`loom.clothos.personas.theme`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.personas.theme import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.theme is deprecated; use loom.clothos.personas.theme instead.",
    DeprecationWarning,
    stacklevel=2,
)
