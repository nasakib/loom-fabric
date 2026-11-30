"""
Backward-compatibility shim for ``loom.clothos.computer_wisdom`` (`loom/clothos/computer_wisdom.py`).

Canonical location: :mod:`loom.clothos.cybersecurity.computer_wisdom`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.cybersecurity.computer_wisdom import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.computer_wisdom is deprecated; use loom.clothos.cybersecurity.computer_wisdom instead.",
    DeprecationWarning,
    stacklevel=2,
)
