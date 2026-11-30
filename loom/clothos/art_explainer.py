"""
Backward-compatibility shim for ``loom.clothos.art_explainer`` (`loom/clothos/art_explainer.py`).

Canonical location: :mod:`loom.clothos.art.explainer`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.art.explainer import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.art_explainer is deprecated; use loom.clothos.art.explainer instead.",
    DeprecationWarning,
    stacklevel=2,
)
