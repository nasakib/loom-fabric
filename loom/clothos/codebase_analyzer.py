"""
Backward-compatibility shim for ``loom.clothos.codebase_analyzer`` (`loom/clothos/codebase_analyzer.py`).

Canonical location: :mod:`loom.clothos.text.codebase_analyzer`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.text.codebase_analyzer import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.codebase_analyzer is deprecated; use loom.clothos.text.codebase_analyzer instead.",
    DeprecationWarning,
    stacklevel=2,
)
