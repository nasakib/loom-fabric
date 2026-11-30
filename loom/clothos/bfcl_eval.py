"""
Backward-compatibility shim for ``loom.clothos.bfcl_eval`` (`loom/clothos/bfcl_eval.py`).

Canonical location: :mod:`loom.clothos.distributed.bfcl_eval`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.distributed.bfcl_eval import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.bfcl_eval is deprecated; use loom.clothos.distributed.bfcl_eval instead.",
    DeprecationWarning,
    stacklevel=2,
)
