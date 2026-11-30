"""
Backward-compatibility shim for ``loom.clothos.sovereign_compute`` (`loom/clothos/sovereign_compute.py`).

Canonical location: :mod:`loom.clothos.runtime.sovereign_compute`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.runtime.sovereign_compute import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.sovereign_compute is deprecated; use loom.clothos.runtime.sovereign_compute instead.",
    DeprecationWarning,
    stacklevel=2,
)
