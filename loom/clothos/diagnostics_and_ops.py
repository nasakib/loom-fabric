"""
Backward-compatibility shim for ``loom.clothos.diagnostics_and_ops`` (`loom/clothos/diagnostics_and_ops.py`).

Canonical location: :mod:`loom.clothos.runtime.diagnostics`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.runtime.diagnostics import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.diagnostics_and_ops is deprecated; use loom.clothos.runtime.diagnostics instead.",
    DeprecationWarning,
    stacklevel=2,
)
