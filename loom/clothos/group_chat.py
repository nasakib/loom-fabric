"""
Backward-compatibility shim for ``loom.clothos.group_chat`` (`loom/clothos/group_chat.py`).

Canonical location: :mod:`loom.clothos.agent.group_chat`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.agent.group_chat import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.group_chat is deprecated; use loom.clothos.agent.group_chat instead.",
    DeprecationWarning,
    stacklevel=2,
)
