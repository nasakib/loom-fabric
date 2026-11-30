"""
Backward-compatibility shim for ``loom.clothos.universal_file_analyzer`` (`loom/clothos/universal_file_analyzer.py`).

Canonical location: :mod:`loom.clothos.text.file_analyzer`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.text.file_analyzer import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.universal_file_analyzer is deprecated; use loom.clothos.text.file_analyzer instead.",
    DeprecationWarning,
    stacklevel=2,
)
