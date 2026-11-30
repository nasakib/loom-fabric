"""
Backward-compatibility shim for ``loom.clothos.steering_controller`` (`loom/clothos/steering_controller.py`).

Canonical location: :mod:`loom.clothos.agent.steering`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.agent.steering import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.steering_controller is deprecated; use loom.clothos.agent.steering instead.",
    DeprecationWarning,
    stacklevel=2,
)
