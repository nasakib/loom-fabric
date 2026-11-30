"""
Backward-compatibility shim for ``loom.clothos.agentic_brain_framework`` (`loom/clothos/agentic_brain_framework.py`).

Canonical location: :mod:`loom.clothos.agent.brain`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.agent.brain import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.agentic_brain_framework is deprecated; use loom.clothos.agent.brain instead.",
    DeprecationWarning,
    stacklevel=2,
)
