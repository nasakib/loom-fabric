"""
Backward-compatibility shim for ``loom.clothos.ui_progress`` (`loom/clothos/ui_progress.py`).

Canonical location: :mod:`loom.clothos.art.ui_progress`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.art.ui_progress import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.ui_progress is deprecated; use loom.clothos.art.ui_progress instead.",
    DeprecationWarning,
    stacklevel=2,
)
