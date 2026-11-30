"""
Backward-compatibility shim for ``loom.clothos.occipital_stream`` (`loom/clothos/occipital_stream.py`).

Canonical location: :mod:`loom.clothos.runtime.occipital_stream`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.runtime.occipital_stream import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.occipital_stream is deprecated; use loom.clothos.runtime.occipital_stream instead.",
    DeprecationWarning,
    stacklevel=2,
)
