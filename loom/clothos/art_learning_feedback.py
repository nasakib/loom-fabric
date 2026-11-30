"""
Backward-compatibility shim for ``loom.clothos.art_learning_feedback`` (`loom/clothos/art_learning_feedback.py`).

Canonical location: :mod:`loom.clothos.art.learning`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.art.learning import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.art_learning_feedback is deprecated; use loom.clothos.art.learning instead.",
    DeprecationWarning,
    stacklevel=2,
)
