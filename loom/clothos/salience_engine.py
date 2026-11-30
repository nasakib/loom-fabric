"""
Backward-compatibility shim for ``loom.clothos.salience_engine`` (`loom/clothos/salience_engine.py`).

Canonical location: :mod:`loom.clothos.agent.salience`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.agent.salience import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.salience_engine is deprecated; use loom.clothos.agent.salience instead.",
    DeprecationWarning,
    stacklevel=2,
)
