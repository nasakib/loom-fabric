"""
Backward-compatibility shim for ``loom.clothos.master_operator`` (`loom/clothos/master_operator.py`).

Canonical location: :mod:`loom.clothos.agent.master_operator`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.agent.master_operator import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.master_operator is deprecated; use loom.clothos.agent.master_operator instead.",
    DeprecationWarning,
    stacklevel=2,
)
