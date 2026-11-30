"""
Backward-compatibility shim for ``loom.clothos.dual_gpu_runner`` (`loom/clothos/dual_gpu_runner.py`).

Canonical location: :mod:`loom.clothos.distributed.dual_gpu`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.distributed.dual_gpu import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.dual_gpu_runner is deprecated; use loom.clothos.distributed.dual_gpu instead.",
    DeprecationWarning,
    stacklevel=2,
)
