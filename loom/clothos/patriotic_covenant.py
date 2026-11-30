"""
Backward-compatibility shim for ``loom.clothos.patriotic_covenant`` (`loom/clothos/patriotic_covenant.py`).

Canonical location: :mod:`loom.clothos.sdk.patriotic_covenant`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.sdk.patriotic_covenant import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.patriotic_covenant is deprecated; use loom.clothos.sdk.patriotic_covenant instead.",
    DeprecationWarning,
    stacklevel=2,
)
