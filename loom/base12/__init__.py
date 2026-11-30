"""
Backward-compatibility shim for ``loom.base12`` (`loom/base12/__init__.py`).

Canonical location: :mod:`loom.radix.dozenal`.  This module is preserved for one
minor release to give existing code time to migrate.  New code should import
from :mod:`loom.radix.dozenal` directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.radix.dozenal import (  # noqa: F401
    Base12Codec,
    DozenalFixedPoint,
    DozenalSymbolSet,
    ASCII_DOZENAL_SYMBOLS,
    ALPHA_DOZENAL_SYMBOLS,
    PITMAN_DOZENAL_SYMBOLS,
)

_warnings.warn(
    "`loom.base12` is deprecated; import from `loom.radix.dozenal` instead.",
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
