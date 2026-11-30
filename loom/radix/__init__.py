"""
Radix Subsystem (`loom/radix/__init__.py`).
==========================================

Canonical polymorphic radix arithmetic and codecs.  Hexadecimal (``radix_base=16``)
is the primary substrate and is exposed via :mod:`loom.radix.hexadecimal`.
Dozenal (``radix_base=12``) remains available for entropy-sensitive rotary
embeddings via :mod:`loom.radix.dozenal`.

The legacy entry points :mod:`loom.base16` and :mod:`loom.base12` are preserved
as deprecation shims that re-export from this package; new code should import
directly from ``loom.radix.hexadecimal`` or ``loom.radix.dozenal``.

The default radix is configurable via :attr:`LoomSettings.radix_base` (default
``16``) and is the single source of truth for the whole runtime.
"""
from __future__ import annotations

from loom.config import get_settings
from loom.radix.hexadecimal import (
    Base16Codec,
    DmaPacketHeader,
    Endianness,
    HEX_LOWER,
    HEX_UPPER,
)
from loom.radix.dozenal import (
    Base12Codec,
    DozenalFixedPoint,
    DozenalSymbolSet,
    ASCII_DOZENAL_SYMBOLS,
    ALPHA_DOZENAL_SYMBOLS,
    PITMAN_DOZENAL_SYMBOLS,
)


def default_base() -> int:
    """Return the runtime's configured canonical radix base."""
    return int(get_settings().radix_base)


def default_alphabet() -> str:
    """Return the alphabet string for the configured canonical radix."""
    return str(get_settings().radix_alphabet)


__all__ = [
    # hexadecimal (canonical)
    "Base16Codec",
    "DmaPacketHeader",
    "Endianness",
    "HEX_LOWER",
    "HEX_UPPER",
    # dozenal (legacy, still fully supported)
    "Base12Codec",
    "DozenalFixedPoint",
    "DozenalSymbolSet",
    "ASCII_DOZENAL_SYMBOLS",
    "ALPHA_DOZENAL_SYMBOLS",
    "PITMAN_DOZENAL_SYMBOLS",
    # helpers
    "default_base",
    "default_alphabet",
]
