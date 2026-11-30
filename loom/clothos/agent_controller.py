"""
Backward-compatibility shim for ``loom.clothos.agent_controller`` (`loom/clothos/agent_controller.py`).

Canonical location: :mod:`loom.clothos.agent.controller`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.agent.controller import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.agent_controller is deprecated; use loom.clothos.agent.controller instead.",
    DeprecationWarning,
    stacklevel=2,
)
