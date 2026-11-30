"""
Backward-compatibility shim for ``loom.clothos.cybersecurity`` (`loom/clothos/cybersecurity.py`).

Canonical location: :mod:`loom.clothos.cybersecurity.core`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.cybersecurity.core import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.cybersecurity is deprecated; use loom.clothos.cybersecurity.core instead.",
    DeprecationWarning,
    stacklevel=2,
)
