"""
Backward-compatibility shim for ``loom.clothos.prompt_developer`` (`loom/clothos/prompt_developer.py`).

Canonical location: :mod:`loom.clothos.sdk.prompt_developer`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.sdk.prompt_developer import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.prompt_developer is deprecated; use loom.clothos.sdk.prompt_developer instead.",
    DeprecationWarning,
    stacklevel=2,
)
