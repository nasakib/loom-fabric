"""
Backward-compatibility shim for ``loom.clothos.useful_work_engine`` (`loom/clothos/useful_work_engine.py`).

Canonical location: :mod:`loom.clothos.runtime.useful_work`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.runtime.useful_work import *  # noqa: F401,F403

# Alias the canonical module object so monkeypatching / module introspection on
# the deprecated path affects the same globals as the canonical module.
import sys as _sys

from loom.clothos.runtime import useful_work as _canonical

_sys.modules[__name__] = _canonical

_warnings.warn(
    "loom.clothos.useful_work_engine is deprecated; use loom.clothos.runtime.useful_work instead.",
    DeprecationWarning,
    stacklevel=2,
)
