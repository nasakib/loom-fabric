"""
Backward-compatibility shim for ``loom.clothos.web_search`` (`loom/clothos/web_search.py`).

Canonical location: :mod:`loom.clothos.text.web_search`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.text.web_search import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.web_search is deprecated; use loom.clothos.text.web_search instead.",
    DeprecationWarning,
    stacklevel=2,
)
