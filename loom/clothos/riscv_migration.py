"""
Backward-compatibility shim for ``loom.clothos.riscv_migration`` (`loom/clothos/riscv_migration.py`).

Canonical location: :mod:`loom.clothos.riscv.migration`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.riscv.migration import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.riscv_migration is deprecated; use loom.clothos.riscv.migration instead.",
    DeprecationWarning,
    stacklevel=2,
)
