"""Sub-package: ``loom.clothos.runtime`` (lazy-loaded).

The runtime surface was reorganized into focused sub-modules
(``sovereign_runtime``, ``unified_autonomous``, ``activity_tracker``, ...).
Each is reachable via its canonical path
(``loom.clothos.runtime.activity_tracker``, ...).

This ``__init__.py`` previously performed eager ``from ... import *`` for all
29 modules.  That closed a circular-import cycle::

    loom.clothos.agent.cli
        -> loom.clothos.activity_tracker (shim)
        -> loom.clothos.runtime            (this package)
        -> loom.clothos.runtime.unified_autonomous
        -> loom.clothos.agent.cli          <- cycle

Because ``cli.py`` wraps the import in ``try/except ImportError``, the cycle
silently degraded ``CurrentlyDoing`` to a stub and left
``file_traverser``/``autonomous_runner``/``self_training`` unavailable.

The lazy resolver below touches each sub-module only on attribute access,
after Python's import machinery has finished binding every visited module.
"""
from __future__ import annotations

import importlib as _importlib


# Sub-module inventory - mirrors the previous eager ``import *`` roster.
_SUBMODULES = (
    "sovereign_runtime",
    "sovereign_compute",
    "autonomous_runner",
    "continuous_orchestrator",
    "unified_autonomous",
    "dev_loop",
    "useful_work",
    "self_evolution",
    "self_training",
    "work_consolidator",
    "working_memory",
    "crystallized",
    "datascience",
    "diagnostics",
    "research_harvester",
    "user_manager",
    "skill_evolver",
    "release_manager",
    "occipital_stream",
    "memory_continuum",
    "activity_tracker",
)


def __getattr__(name: str):
    """Resolve a sub-module lazily (PEP 562)."""
    if name in _SUBMODULES:
        return _importlib.import_module(f"loom.clothos.runtime.{name}")
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__():
    return sorted(_SUBMODULES)


__all__ = list(_SUBMODULES)
