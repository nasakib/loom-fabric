"""
Backward-compatibility shim for ``loom.clothos.directory_context`` (`loom/clothos/directory_context.py`).

Canonical location: :mod:`loom.clothos.text.directory_context`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.text.directory_context import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.directory_context is deprecated; use loom.clothos.text.directory_context instead.",
    DeprecationWarning,
    stacklevel=2,
)
