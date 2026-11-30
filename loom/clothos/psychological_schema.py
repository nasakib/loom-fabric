"""
Backward-compatibility shim for ``loom.clothos.psychological_schema`` (`loom/clothos/psychological_schema.py`).

Canonical location: :mod:`loom.clothos.agent.psychology`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.agent.psychology import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.psychological_schema is deprecated; use loom.clothos.agent.psychology instead.",
    DeprecationWarning,
    stacklevel=2,
)
