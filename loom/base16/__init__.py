"""
Backward-compatibility shim for ``loom.base16`` (`loom/base16/__init__.py`).

Canonical location: :mod:`loom.radix.hexadecimal`.  This module is preserved
for one minor release to give existing code time to migrate.  New code should
import from :mod:`loom.radix.hexadecimal` directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.radix.hexadecimal import (  # noqa: F401
    Base16Codec,
    DmaPacketHeader,
    Endianness,
    HEX_LOWER,
    HEX_UPPER,
)

_warnings.warn(
    "`loom.base16` is deprecated; import from `loom.radix.hexadecimal` instead.",
    DeprecationWarning,
    stacklevel=2,
)

__all__ = [
    "Base16Codec",
    "DmaPacketHeader",
    "Endianness",
    "HEX_LOWER",
    "HEX_UPPER",
]
