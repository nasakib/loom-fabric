# Copyright (c) 2026 Najmos Sakib / VectorCore Holdings, LLC.
# SPDX-License-Identifier: AGPL-3.0-or-later
"""
Dozenal Radix Subsystem (`loom/radix/dozenal/__init__.py`).
===========================================================

Legacy radix, retained for entropy-sensitive rotary embeddings (base-12
terminating fractions such as ``1/3 = 0.4_12``).

No longer the runtime default; ``LoomSettings.radix_base`` defaults to 16,
and the canonical facade lives in :mod:`loom.radix.hexadecimal`.

Prior location: :mod:`loom.base12` (deprecated, retained as a re-export shim).
"""
from __future__ import annotations

from loom.radix.dozenal.codec import (
    Base12Codec,
    DozenalFixedPoint,
    DozenalSymbolSet,
    ASCII_DOZENAL_SYMBOLS,
    ALPHA_DOZENAL_SYMBOLS,
    PITMAN_DOZENAL_SYMBOLS,
)

__all__ = [
    "Base12Codec",
    "DozenalFixedPoint",
    "DozenalSymbolSet",
    "ASCII_DOZENAL_SYMBOLS",
    "ALPHA_DOZENAL_SYMBOLS",
    "PITMAN_DOZENAL_SYMBOLS",
]
