"""
Backward-compatibility shim for ``loom.clothos.fabric_optimizer`` (`loom/clothos/fabric_optimizer.py`).

Canonical location: :mod:`loom.clothos.distributed.fabric_optimizer`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.distributed.fabric_optimizer import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.fabric_optimizer is deprecated; use loom.clothos.distributed.fabric_optimizer instead.",
    DeprecationWarning,
    stacklevel=2,
)
