"""
Backward-compatibility shim for ``loom.clothos.kernel`` (`loom/clothos/kernel.py`).

Canonical location: :mod:`loom.clothos.kernel.kernel`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.kernel.kernel import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.kernel is deprecated; use loom.clothos.kernel.kernel instead.",
    DeprecationWarning,
    stacklevel=2,
)
