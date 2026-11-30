"""
Backward-compatibility shim for ``loom.base16.codec`` (`loom/base16/codec.py`).

Canonical location: :mod:`loom.radix.hexadecimal.codec`.  This module is preserved
for one minor release to give existing code time to migrate.  New code should
import from :mod:`loom.radix.hexadecimal.codec` directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.radix.hexadecimal.codec import *  # noqa: F401,F403
from loom.radix.hexadecimal.codec import Base16Codec, DmaPacketHeader, Endianness  # noqa: F401
from loom.radix.hexadecimal.codec import HEX_LOWER, HEX_UPPER  # noqa: F401

_warnings.warn(
    "`loom.base16.codec` is deprecated; use `loom.radix.hexadecimal.codec` instead.",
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
