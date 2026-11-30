# Copyright (c) 2026 Najmos Sakib / VectorCore Holdings, LLC.
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Hexadecimal Radix Subsystem (`loom/radix/hexadecimal/__init__.py`).
====================================================================

Canonical radix for the Loom runtime (``radix_base = 16`` by default).

Implements nibble-aligned hexadecimal encoding, decoding, DMA descriptor
framing, capability beacon serialization, and CRC32 packet helpers.

Prior location: :mod:`loom.base16` (deprecated, retained as a re-export shim).
"""
from __future__ import annotations

from loom.radix.hexadecimal.codec import (
    Base16Codec,
    DmaPacketHeader,
    Endianness,
    HEX_LOWER,
    HEX_UPPER,
)

__all__ = [
    "Base16Codec",
    "DmaPacketHeader",
    "Endianness",
    "HEX_LOWER",
    "HEX_UPPER",
]
