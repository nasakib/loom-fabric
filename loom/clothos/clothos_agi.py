"""
Backward-compatibility shim for ``loom.clothos.clothos_agi`` (`loom/clothos/clothos_agi.py`).

Canonical location: :mod:`loom.clothos.agent.agi`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.agent.agi import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.clothos_agi is deprecated; use loom.clothos.agent.agi instead.",
    DeprecationWarning,
    stacklevel=2,
)
