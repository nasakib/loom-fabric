"""
Backward-compatibility shim for ``loom.clothos.stealth_sentry`` (`loom/clothos/stealth_sentry.py`).

Canonical location: :mod:`loom.clothos.cybersecurity.stealth_sentry`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.cybersecurity.stealth_sentry import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.stealth_sentry is deprecated; use loom.clothos.cybersecurity.stealth_sentry instead.",
    DeprecationWarning,
    stacklevel=2,
)
