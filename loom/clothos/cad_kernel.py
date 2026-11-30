"""
Backward-compatibility shim for ``loom.clothos.cad_kernel`` (`loom/clothos/cad_kernel.py`).

Canonical location: :mod:`loom.clothos.art.cad_kernel`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.art.cad_kernel import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.cad_kernel is deprecated; use loom.clothos.art.cad_kernel instead.",
    DeprecationWarning,
    stacklevel=2,
)
