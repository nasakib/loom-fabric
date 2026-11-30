"""
Backward-compatibility shim for ``loom.clothos.windows_symbiosis`` (`loom/clothos/windows_symbiosis.py`).

Canonical location: :mod:`loom.clothos.kernel.windows_symbiosis`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.kernel.windows_symbiosis import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.windows_symbiosis is deprecated; use loom.clothos.kernel.windows_symbiosis instead.",
    DeprecationWarning,
    stacklevel=2,
)
