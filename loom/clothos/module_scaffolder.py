"""
Backward-compatibility shim for ``loom.clothos.module_scaffolder`` (`loom/clothos/module_scaffolder.py`).

Canonical location: :mod:`loom.clothos.sdk.module_scaffolder`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.sdk.module_scaffolder import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.module_scaffolder is deprecated; use loom.clothos.sdk.module_scaffolder instead.",
    DeprecationWarning,
    stacklevel=2,
)
