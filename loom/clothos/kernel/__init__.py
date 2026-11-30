"""Sub-package: ``loom.clothos.kernel`` (lazy-loaded).

The ClothOS kernel surface was reorganized into focused sub-modules
(``kernel``, ``fs``, ``process_manager``, ``shell``, ``hal``,
``posix_compat``, ``rosetta``, ``storage``, ``storage_hierarchy``,
``windows_symbiosis``, ``shapeshift``).  Each is reachable via the
canonical path (``loom.clothos.kernel.fs``, ``loom.clothos.kernel.kernel``,
...).  This ``__init__.py`` keeps the legacy flat API working through a
**lazy** attribute resolver — both submodule access
(``loom.clothos.kernel.fs``) and the historical top-level re-exports
(``from loom.clothos.kernel import ClothOSKernel``) — without rebuilding
the eager import graph that previously closed a circular-import cycle via::

    driver_manager → loom.clothos.fs (shim)
                  → loom.clothos.kernel.fs
                  → loom.clothos.kernel.kernel
                  → loom.clothos.moltbook_bridge (shim)
                  → loom.clothos.agent.* → ... → sdk.sdk
                  → from loom.clothos.fs        ← cycle

The lazy resolver below touches each submodule only on attribute access,
which always happens after Python's import machinery has finished binding
every visited module.  This breaks the eager cascade entirely.

See :mod:`loom.clothos._compat` for the analogous top-level facade
(``from loom.clothos import X``).
"""
from __future__ import annotations

import importlib as _importlib


# ---------------------------------------------------------------------------
# Submodule inventory — once a sub-module is in this tuple, ``from
# loom.clothos.kernel import X`` works as long as X is one of these
# sub-module names.  The roster mirrors the historical content of the
# (now-removed) eager ``from … import *`` block.
# ---------------------------------------------------------------------------
_SUBMODULES = (
    "kernel",
    "fs",
    "process_manager",
    "shell",
    "hal",
    "posix_compat",
    "rosetta",
    "storage",
    "storage_hierarchy",
    "windows_symbiosis",
    "shapeshift",
)


# ---------------------------------------------------------------------------
# Symbol → canonical-module map.  These names were re-exported onto
# ``loom.clothos.kernel`` by the old eager ``__init__.py`` so old code
# such as ``from loom.clothos.kernel import ClothOSKernel`` continues to
# resolve.  New code should import from the canonical sub-module path
# (``from loom.clothos.kernel.kernel import ClothOSKernel``).
# ---------------------------------------------------------------------------
_SYMBOL_MAP = {
    # ---- kernel.py ----
    "ClothOSStateSnapshot": "loom.clothos.kernel.kernel",
    "ClothOSKernel": "loom.clothos.kernel.kernel",
    "KernelPriorityLevel": "loom.clothos.kernel.kernel",
    # ---- fs.py ----
    "ClothFS": "loom.clothos.kernel.fs",
    "cloth_fs": "loom.clothos.kernel.fs",
    "Inode": "loom.clothos.kernel.fs",
    "InodeType": "loom.clothos.kernel.fs",
    "FileDescriptor": "loom.clothos.kernel.fs",
    # ---- process_manager.py ----
    "ClothOSProcessManager": "loom.clothos.kernel.process_manager",
    "get_process_manager": "loom.clothos.kernel.process_manager",
    "ProcessControlBlock": "loom.clothos.kernel.process_manager",
    "ProcessState": "loom.clothos.kernel.process_manager",
    "PriorityRing": "loom.clothos.kernel.process_manager",
    "Signal": "loom.clothos.kernel.process_manager",
    # ---- shell.py ----
    "ClothOSShell": "loom.clothos.kernel.shell",
    "get_clothos_shell": "loom.clothos.kernel.shell",
    "ShellResult": "loom.clothos.kernel.shell",
    # ---- hal.py ----
    "HardwareAbstractionLayer": "loom.clothos.kernel.hal",
    "get_hal": "loom.clothos.kernel.hal",
    "HardwareProfile": "loom.clothos.kernel.hal",
    "PlatformTarget": "loom.clothos.kernel.hal",
    "AcceleratorBackend": "loom.clothos.kernel.hal",
    # ---- rosetta.py ----
    "RosettaStoneEngine": "loom.clothos.kernel.rosetta",
    "get_rosetta_stone": "loom.clothos.kernel.rosetta",
    "RosettaTranslatedCommand": "loom.clothos.kernel.rosetta",
    # ---- storage_hierarchy.py ----
    "StorageHierarchyManager": "loom.clothos.kernel.storage_hierarchy",
    # ---- shapeshift.py ----
    "ShapeShiftEngine": "loom.clothos.kernel.shapeshift",
    "shape_shift": "loom.clothos.kernel.shapeshift",
    "StretchTensor": "loom.clothos.kernel.shapeshift",
    "TunnelingAperture": "loom.clothos.kernel.shapeshift",
    "MorphedTensor": "loom.clothos.kernel.shapeshift",
    # ---- windows_symbiosis.py ----
    "WindowsSymbiosisManager": "loom.clothos.kernel.windows_symbiosis",
    "get_windows_symbiosis_manager": "loom.clothos.kernel.windows_symbiosis",
    "SymbiosisStage": "loom.clothos.kernel.windows_symbiosis",
}


def __getattr__(name: str):
    """Resolve ``name`` from the canonical location, deferring imports.

    Two cases:
    1. ``name`` is one of the sub-module names in :data:`_SUBMODULES` —
       returns the loaded sub-module as an attribute of this package.
    2. ``name`` is a previously top-level symbol listed in
       :data:`_SYMBOL_MAP` — imports the canonical host module and
       returns the named attribute.

    Anything else raises :class:`AttributeError`.
    """
    if name in _SUBMODULES:
        return _importlib.import_module(f"loom.clothos.kernel.{name}")
    canonical = _SYMBOL_MAP.get(name)
    if canonical is not None:
        mod = _importlib.import_module(canonical)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__():
    return sorted(set(_SUBMODULES) | set(_SYMBOL_MAP))


__all__ = sorted(set(_SUBMODULES) | set(_SYMBOL_MAP))
