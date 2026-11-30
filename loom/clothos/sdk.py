"""
Backward-compatibility shim for ``loom.clothos.sdk`` (`loom/clothos/sdk.py`).

Canonical location: :mod:`loom.clothos.sdk.sdk`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.sdk.sdk import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.sdk is deprecated; use loom.clothos.sdk.sdk instead.",
    DeprecationWarning,
    stacklevel=2,
)
