"""
Backward-compatibility shim for ``loom.clothos.agent_cli`` (`loom/clothos/agent_cli.py`).

Canonical location: :mod:`loom.clothos.agent.cli`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.agent.cli import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.agent_cli is deprecated; use loom.clothos.agent.cli instead.",
    DeprecationWarning,
    stacklevel=2,
)
