"""Sub-package: ``loom.clothos.text`` (lazy-loaded).

Modules are reachable at their canonical paths
(``loom.clothos.text.<module>``).  This package used to perform
eager ``from ... import *`` for every module, which closed circular-import
cycles with the ``loom.clothos.*`` compatibility shims until Python
reported "partially initialized module".  The PEP 562 resolver below
defers each import until the attribute is actually accessed.
"""
from __future__ import annotations

import importlib as _importlib


_SUBMODULES = (
    "answering",
    "doc_parser",
    "web_search",
    "file_analyzer",
    "file_traverser",
    "codebase_analyzer",
    "code_interpreter",
    "directory_context",
)


def __getattr__(name: str):
    """Resolve a sub-module (or mapped legacy symbol) lazily (PEP 562)."""
    if name in _SUBMODULES:
        return _importlib.import_module(f"loom.clothos.text.{name}")
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__():
    return sorted(_SUBMODULES)


__all__ = list(_SUBMODULES)
