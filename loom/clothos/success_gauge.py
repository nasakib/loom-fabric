"""
Backward-compatibility shim for ``loom.clothos.success_gauge`` (`loom/clothos/success_gauge.py`).

Canonical location: :mod:`loom.clothos.agent.success_gauge`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.agent.success_gauge import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.success_gauge is deprecated; use loom.clothos.agent.success_gauge instead.",
    DeprecationWarning,
    stacklevel=2,
)
