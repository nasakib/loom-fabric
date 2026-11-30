"""Sub-package: ``loom.clothos.agent`` (lazy-loaded).

Public surface is reachable through the canonical sub-module paths
(``loom.clothos.agent.cli``, ``loom.clothos.agent.success_gauge``, ...).
This ``__init__.py`` keeps the historical pattern
``from loom.clothos.agent import X`` working via a *lazy* attribute
resolver: instead of importing every submodule eagerly at ``__init__``
time, the resolver touches each canonical module only when an attribute
is accessed.

This pattern is necessary because several ``loom.clothos.agent.*``
modules form a sub-graph that, when imported eagerly from this
``__init__``, closes a circular-import cycle through
``loom.clothos.drivers.driver_manager``.  See the comment in
:mod:`loom.clothos.agent.success_gauge` for the cycle diagram.  Lazy
loading defers those imports until after Python's import machinery has
finished binding every visited module in the chain.

See :mod:`loom.clothos._compat` and ``loom/clothos/kernel/__init__.py``
for the analogous top-level and kernel facades.
"""
from __future__ import annotations

import importlib as _importlib


# Sub-modules that this package used to re-export eagerly.  Each entry
# makes ``loom.clothos.agent.<submodule>`` resolve on attribute access.
_SUBMODULES = (
    "cli",
    "controller",
    "brain",
    "deliberation",
    "session",
    "task_delegator",
    "group_chat",
    "terminal",
    "terminal_engine",
    "input_bridge",
    "master_operator",
    "success_gauge",
    "salience",
    "thought_stream",
    "psychology",
    "agi",
    "progenetic",
    "moltbook_bridge",
    "opencode_bridge",
    "steering",
)


def __getattr__(name: str):
    """Return the named sub-module on attribute access.

    Historical top-level re-exports of agent's symbols are NOT
    reproduced here — the canonical pattern is
    ``from loom.clothos.agent.<submodule> import X``.  The top-level
    facade at :mod:`loom.clothos` (the ``loom.clothos`` package's
    ``__init__.py``) covers the legacy ``from loom.clothos import X``
    surface for cross-package access.
    """
    if name in _SUBMODULES:
        return _importlib.import_module(f"loom.clothos.agent.{name}")
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__():
    return sorted(_SUBMODULES)


__all__ = list(_SUBMODULES)
