"""
Backward-compatibility shim for ``loom.clothos.mesh_discovery`` (`loom/clothos/mesh_discovery.py`).

Canonical location: :mod:`loom.clothos.distributed.mesh_discovery`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.distributed.mesh_discovery import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.mesh_discovery is deprecated; use loom.clothos.distributed.mesh_discovery instead.",
    DeprecationWarning,
    stacklevel=2,
)
