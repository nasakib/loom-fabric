"""
Backward-compatibility shim for ``loom.clothos.continuous_24x7_orchestrator`` (`loom/clothos/continuous_24x7_orchestrator.py`).

Canonical location: :mod:`loom.clothos.runtime.continuous_orchestrator`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.runtime.continuous_orchestrator import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.continuous_24x7_orchestrator is deprecated; use loom.clothos.runtime.continuous_orchestrator instead.",
    DeprecationWarning,
    stacklevel=2,
)

if __name__ == "__main__":
    from loom.clothos.runtime.continuous_orchestrator import main as _main

    raise SystemExit(_main())
