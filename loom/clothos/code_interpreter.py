"""
Backward-compatibility shim for ``loom.clothos.code_interpreter`` (`loom/clothos/code_interpreter.py`).

Canonical location: :mod:`loom.clothos.text.code_interpreter`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.text.code_interpreter import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.code_interpreter is deprecated; use loom.clothos.text.code_interpreter instead.",
    DeprecationWarning,
    stacklevel=2,
)
