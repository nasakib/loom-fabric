"""
Backward-compatibility shim for ``loom.clothos.dev_loop`` (`loom/clothos/dev_loop.py`).

Canonical location: :mod:`loom.clothos.runtime.dev_loop`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.runtime.dev_loop import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.dev_loop is deprecated; use loom.clothos.runtime.dev_loop instead.",
    DeprecationWarning,
    stacklevel=2,
)
