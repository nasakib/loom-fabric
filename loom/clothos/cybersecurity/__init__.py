"""Sub-package: ``loom.clothos.cybersecurity`` (lazy-loaded).

Modules are reachable at their canonical paths
(``loom.clothos.cybersecurity.<module>``).  This package used to perform
eager ``from ... import *`` for every module, which closed circular-import
cycles with the ``loom.clothos.*`` compatibility shims until Python
reported "partially initialized module".  The PEP 562 resolver below
defers each import until the attribute is actually accessed.
"""
from __future__ import annotations

import importlib as _importlib


_SUBMODULES = (
    "core",
    "stealth_sentry",
    "computer_wisdom",
)


_SYMBOL_MAP = {
    "cybersecurity_engine": "loom.clothos.cybersecurity.core",
}


def __getattr__(name: str):
    """Resolve a sub-module (or mapped legacy symbol) lazily (PEP 562)."""
    if name in _SUBMODULES:
        return _importlib.import_module(f"loom.clothos.cybersecurity.{name}")
    _canonical = _SYMBOL_MAP.get(name)
    if _canonical is not None:
        return getattr(_importlib.import_module(_canonical), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__():
    return sorted(set(_SUBMODULES) | set(_SYMBOL_MAP))


__all__ = sorted(set(_SUBMODULES) | set(_SYMBOL_MAP))
