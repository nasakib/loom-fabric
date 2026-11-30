"""
Backward-compatibility shim for ``loom.clothos.riscv_tpu_emulator`` (`loom/clothos/riscv_tpu_emulator.py`).

Canonical location: :mod:`loom.clothos.riscv.tpu_emulator`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.riscv.tpu_emulator import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.riscv_tpu_emulator is deprecated; use loom.clothos.riscv.tpu_emulator instead.",
    DeprecationWarning,
    stacklevel=2,
)
