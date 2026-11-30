"""
Backward-compatibility shim for ``loom.clothos.file_traverser`` (`loom/clothos/file_traverser.py`).

Canonical location: :mod:`loom.clothos.text.file_traverser`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.text.file_traverser import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.file_traverser is deprecated; use loom.clothos.text.file_traverser instead.",
    DeprecationWarning,
    stacklevel=2,
)
