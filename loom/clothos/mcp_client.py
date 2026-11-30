"""
Backward-compatibility shim for ``loom.clothos.mcp_client`` (`loom/clothos/mcp_client.py`).

Canonical location: :mod:`loom.clothos.sdk.mcp_client`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.sdk.mcp_client import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.mcp_client is deprecated; use loom.clothos.sdk.mcp_client instead.",
    DeprecationWarning,
    stacklevel=2,
)
