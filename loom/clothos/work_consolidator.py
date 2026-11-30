"""
Backward-compatibility shim for ``loom.clothos.work_consolidator`` (`loom/clothos/work_consolidator.py`).

Canonical location: :mod:`loom.clothos.runtime.work_consolidator`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.runtime.work_consolidator import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.work_consolidator is deprecated; use loom.clothos.runtime.work_consolidator instead.",
    DeprecationWarning,
    stacklevel=2,
)
