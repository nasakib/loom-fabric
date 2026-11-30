"""
Backward-compatibility shim for ``loom.clothos.multimodal_synth`` (`loom/clothos/multimodal_synth.py`).

Canonical location: :mod:`loom.clothos.art.multimodal_synth`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.art.multimodal_synth import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.multimodal_synth is deprecated; use loom.clothos.art.multimodal_synth instead.",
    DeprecationWarning,
    stacklevel=2,
)
