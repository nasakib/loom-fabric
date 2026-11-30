"""
Backward-compatibility shim for ``loom.clothos.cluster_worker`` (`loom/clothos/cluster_worker.py`).

Canonical location: :mod:`loom.clothos.distributed.cluster_worker`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.distributed.cluster_worker import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.cluster_worker is deprecated; use loom.clothos.distributed.cluster_worker instead.",
    DeprecationWarning,
    stacklevel=2,
)
