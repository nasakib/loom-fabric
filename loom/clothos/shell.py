"""
Backward-compatibility shim for ``loom.clothos.shell`` (`loom/clothos/shell.py`).

Canonical location: :mod:`loom.clothos.kernel.shell`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.kernel.shell import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.shell is deprecated; use loom.clothos.kernel.shell instead.",
    DeprecationWarning,
    stacklevel=2,
)
