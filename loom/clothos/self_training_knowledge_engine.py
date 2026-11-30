"""
Backward-compatibility shim for ``loom.clothos.self_training_knowledge_engine`` (`loom/clothos/self_training_knowledge_engine.py`).

Canonical location: :mod:`loom.clothos.runtime.self_training`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.runtime.self_training import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.self_training_knowledge_engine is deprecated; use loom.clothos.runtime.self_training instead.",
    DeprecationWarning,
    stacklevel=2,
)
