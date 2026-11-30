"""
Backward-compatibility shim for ``loom.clothos.creative_art`` (`loom/clothos/creative_art.py`).

Canonical location: :mod:`loom.clothos.art.creative_art`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.art.creative_art import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.creative_art is deprecated; use loom.clothos.art.creative_art instead.",
    DeprecationWarning,
    stacklevel=2,
)
