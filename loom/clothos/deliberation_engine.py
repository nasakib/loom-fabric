"""
Backward-compatibility shim for ``loom.clothos.deliberation_engine`` (`loom/clothos/deliberation_engine.py`).

Canonical location: :mod:`loom.clothos.agent.deliberation`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.agent.deliberation import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.deliberation_engine is deprecated; use loom.clothos.agent.deliberation instead.",
    DeprecationWarning,
    stacklevel=2,
)
