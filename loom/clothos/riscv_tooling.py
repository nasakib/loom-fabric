"""
Backward-compatibility shim for ``loom.clothos.riscv_tooling`` (`loom/clothos/riscv_tooling.py`).

Canonical location: :mod:`loom.clothos.riscv.tooling`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.riscv.tooling import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.riscv_tooling is deprecated; use loom.clothos.riscv.tooling instead.",
    DeprecationWarning,
    stacklevel=2,
)
