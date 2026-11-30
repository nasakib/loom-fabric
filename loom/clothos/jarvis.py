"""
Backward-compatibility shim for ``loom.clothos.jarvis`` (`loom/clothos/jarvis.py`).

Canonical location: :mod:`loom.clothos.personas.jarvis`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.personas.jarvis import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.jarvis is deprecated; use loom.clothos.personas.jarvis instead.",
    DeprecationWarning,
    stacklevel=2,
)
