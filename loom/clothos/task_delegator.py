"""
Backward-compatibility shim for ``loom.clothos.task_delegator`` (`loom/clothos/task_delegator.py`).

Canonical location: :mod:`loom.clothos.agent.task_delegator`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.agent.task_delegator import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.task_delegator is deprecated; use loom.clothos.agent.task_delegator instead.",
    DeprecationWarning,
    stacklevel=2,
)
