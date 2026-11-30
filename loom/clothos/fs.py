"""
Backward-compatibility shim for ``loom.clothos.fs`` (`loom/clothos/fs.py`).

Canonical location: :mod:`loom.clothos.kernel.fs`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.kernel.fs import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.fs is deprecated; use loom.clothos.kernel.fs instead.",
    DeprecationWarning,
    stacklevel=2,
)
