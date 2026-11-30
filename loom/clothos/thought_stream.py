"""
Backward-compatibility shim for ``loom.clothos.thought_stream`` (`loom/clothos/thought_stream.py`).

Canonical location: :mod:`loom.clothos.agent.thought_stream`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.agent.thought_stream import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.thought_stream is deprecated; use loom.clothos.agent.thought_stream instead.",
    DeprecationWarning,
    stacklevel=2,
)
