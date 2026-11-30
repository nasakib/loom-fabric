"""
Backward-compatibility shim for ``loom.clothos.datascience_monster`` (`loom/clothos/datascience_monster.py`).

Canonical location: :mod:`loom.clothos.runtime.datascience`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.runtime.datascience import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.datascience_monster is deprecated; use loom.clothos.runtime.datascience instead.",
    DeprecationWarning,
    stacklevel=2,
)
