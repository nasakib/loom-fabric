"""
Backward-compatibility shim for ``loom.clothos.ui_designer`` (`loom/clothos/ui_designer.py`).

Canonical location: :mod:`loom.clothos.art.ui_designer`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.art.ui_designer import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.ui_designer is deprecated; use loom.clothos.art.ui_designer instead.",
    DeprecationWarning,
    stacklevel=2,
)
