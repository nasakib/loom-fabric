"""
Backward-compatibility shim for ``loom.clothos.wcoss`` (`loom/clothos/wcoss.py`).

Canonical location: :mod:`loom.clothos.personas.wcoss`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.personas.wcoss import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.wcoss is deprecated; use loom.clothos.personas.wcoss instead.",
    DeprecationWarning,
    stacklevel=2,
)
