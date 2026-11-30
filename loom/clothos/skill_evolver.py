"""
Backward-compatibility shim for ``loom.clothos.skill_evolver`` (`loom/clothos/skill_evolver.py`).

Canonical location: :mod:`loom.clothos.runtime.skill_evolver`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.runtime.skill_evolver import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.skill_evolver is deprecated; use loom.clothos.runtime.skill_evolver instead.",
    DeprecationWarning,
    stacklevel=2,
)
