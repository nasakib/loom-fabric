"""
Backward-compatibility shim for ``loom.clothos.autonomous_runner`` (`loom/clothos/autonomous_runner.py`).

Canonical location: :mod:`loom.clothos.runtime.autonomous_runner`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.runtime.autonomous_runner import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.autonomous_runner is deprecated; use loom.clothos.runtime.autonomous_runner instead.",
    DeprecationWarning,
    stacklevel=2,
)
