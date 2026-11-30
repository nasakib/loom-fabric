"""
Backward-compatibility shim for ``loom.clothos.working_memory`` (`loom/clothos/working_memory.py`).

Canonical location: :mod:`loom.clothos.runtime.working_memory`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.runtime.working_memory import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.working_memory is deprecated; use loom.clothos.runtime.working_memory instead.",
    DeprecationWarning,
    stacklevel=2,
)
