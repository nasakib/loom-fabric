"""
Backward-compatibility shim for ``loom.clothos.x86_hal_emulator`` (`loom/clothos/x86_hal_emulator.py`).

Canonical location: :mod:`loom.clothos.riscv.x86_hal_emulator`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.riscv.x86_hal_emulator import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.x86_hal_emulator is deprecated; use loom.clothos.riscv.x86_hal_emulator instead.",
    DeprecationWarning,
    stacklevel=2,
)
