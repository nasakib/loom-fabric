"""
Backward-compatibility shim for ``loom.clothos.progenetic_agent`` (`loom/clothos/progenetic_agent.py`).

Canonical location: :mod:`loom.clothos.agent.progenetic`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.agent.progenetic import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.progenetic_agent is deprecated; use loom.clothos.agent.progenetic instead.",
    DeprecationWarning,
    stacklevel=2,
)
