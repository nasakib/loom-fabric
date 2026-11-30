"""
Backward-compatibility shim for ``loom.clothos.posix_compat`` (`loom/clothos/posix_compat.py`).

Canonical location: :mod:`loom.clothos.kernel.posix_compat`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.kernel.posix_compat import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.posix_compat is deprecated; use loom.clothos.kernel.posix_compat instead.",
    DeprecationWarning,
    stacklevel=2,
)
