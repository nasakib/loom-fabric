"""Sub-package: ``loom.clothos.sdk`` (lazy-loaded).

Public surface reachable via canonical sub-module paths
(``loom.clothos.sdk.sdk``, ``loom.clothos.sdk.patriotic_covenant``, ...).
This ``__init__.py`` keeps the historical pattern
``from loom.clothos.sdk import X`` working via a lazy ``__getattr__``
that defers each canonical sub-module's import until first attribute
access.  Lazy loading is required because the eager ``from
loom.clothos.sdk.sdk import *`` previously imported
:mod:`loom.clothos.sandbox_virtualizer` (a kernel sibling), which then
pulled :class:`ClothOSDriverManager` — closing a circular-import cycle
during the clothos.agent → kernel → sdk traversal.

See :mod:`loom.clothos.kernel` and :mod:`loom.clothos.agent` for the
analogous lazy __init__.
"""
from __future__ import annotations

import importlib as _importlib


_SUBMODULES = (
    "mcp_client",
    "module_scaffolder",
    "package_manager",
    "patriotic_covenant",
    "prompt_developer",
    "sdk",
)


# Symbol → canonical-module map.  These names were re-exported onto
# ``loom.clothos.sdk`` by the old eager __init__.py; legacy code does
# ``from loom.clothos.sdk import ring`` etc.  New code should import
# from the canonical sub-module path.
_SYMBOL_MAP = {
    # ---- sdk.py (developer SDK) ----
    "ring": "loom.clothos.sdk.sdk",
    "energy_budget": "loom.clothos.sdk.sdk",
    "sandbox": "loom.clothos.sdk.sdk",
    "kuramoto_sync": "loom.clothos.sdk.sdk",
    "epistemic_checkpoint": "loom.clothos.sdk.sdk",
    "clothos": "loom.clothos.sdk.sdk",
    "ClothOSClient": "loom.clothos.sdk.sdk",
    "ThermodynamicBudgetExceeded": "loom.clothos.sdk.sdk",
    "P0": "loom.clothos.sdk.sdk",
    "P1": "loom.clothos.sdk.sdk",
    "P2": "loom.clothos.sdk.sdk",
    "P3": "loom.clothos.sdk.sdk",
    "P4": "loom.clothos.sdk.sdk",
    "P5": "loom.clothos.sdk.sdk",
}


def __getattr__(name: str):
    if name in _SUBMODULES:
        return _importlib.import_module(f"loom.clothos.sdk.{name}")
    canonical = _SYMBOL_MAP.get(name)
    if canonical is not None:
        mod = _importlib.import_module(canonical)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__():
    return sorted(set(_SUBMODULES) | set(_SYMBOL_MAP))


__all__ = sorted(set(_SUBMODULES) | set(_SYMBOL_MAP))
