"""
Backward-compatibility shim for ``loom.clothos.research_harvester`` (`loom/clothos/research_harvester.py`).

Canonical location: :mod:`loom.clothos.runtime.research_harvester`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.runtime.research_harvester import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.research_harvester is deprecated; use loom.clothos.runtime.research_harvester instead.",
    DeprecationWarning,
    stacklevel=2,
)
