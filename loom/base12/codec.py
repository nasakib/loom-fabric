"""
Backward-compatibility shim for ``loom.base12.codec`` (`loom/base12/codec.py`).

Canonical location: :mod:`loom.radix.dozenal.codec`.  This module is preserved
for one minor release to give existing code time to migrate.  New code should
import from :mod:`loom.radix.dozenal.codec` directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.radix.dozenal.codec import *  # noqa: F401,F403
from loom.radix.dozenal.codec import (  # noqa: F401
    Base12Codec, DozenalFixedPoint, DozenalSymbolSet,
    ASCII_DOZENAL_SYMBOLS, ALPHA_DOZENAL_SYMBOLS, PITMAN_DOZENAL_SYMBOLS,
)

_warnings.warn(
    "`loom.base12.codec` is deprecated; use `loom.radix.dozenal.codec` instead.",
    DeprecationWarning,
    stacklevel=2,
)

__all__ = [
    "Base12Codec",
    "DozenalFixedPoint",
    "DozenalSymbolSet",
    "ASCII_DOZENAL_SYMBOLS",
    "ALPHA_DOZENAL_SYMBOLS",
    "PITMAN_DOZENAL_SYMBOLS",
]
