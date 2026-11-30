"""
Roll back the previous fabric-dempte move: return all files from
``loom/fabric/_legacy/`` to ``loom/fabric/<original_name>.py``.

The cleaner coherence model for this codebase:

* Top-level ``fabric/{ipc,routing,discovery}/`` is the canonical slim mesh.
* ``loom/fabric/<file>.py`` continues to host the historical 46-file
  kitchen-sink *as deprecated* — its imports still work, but every
  ``from loom.fabric import X`` triggers a DeprecationWarning.
* ``loom/fabric/_legacy/`` is removed; the 46 files live at their
  original flat paths.

This script also installs a deprecation ``__init__.py`` at loom/fabric/
that re-exports the slim canonical surface.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\natsa\Documents\loom-fabric")
LOOM_FABRIC = ROOT / "loom" / "fabric"
LEGACY = LOOM_FABRIC / "_legacy"


def _git_mv(src: Path, dst: Path) -> bool:
    r = subprocess.run(["git", "mv", "-f",
                        str(src.relative_to(ROOT)),
                        str(dst.relative_to(ROOT))],
                       cwd=ROOT, capture_output=True, text=True)
    return r.returncode == 0


def main() -> int:
    if not LEGACY.is_dir():
        print("loom/fabric/_legacy/ not present; nothing to roll back.")
        return 0

    n = 0
    for entry in LEGACY.iterdir():
        target = LOOM_FABRIC / entry.name
        if _git_mv(entry, target):
            n += 1
        else:
            # Fallback if git fails
            print(f"  manual: move {entry} -> {target}")
    # remove the now-empty _legacy/ dir
    try:
        LEGACY.rmdir()
    except OSError:
        # not empty or otherwise not removable; ignore
        pass

    print(f"restored {n} entries from _legacy/ to loom/fabric/")

    shim = '''"""
Backward-compatibility facade for ``loom.fabric`` (`loom/fabric/__init__.py`).

The canonical mesh surface lives at the top-level ``fabric`` package
(`fabric.ipc`, `fabric.routing`, `fabric.discovery`). The 46-file flat
``loom/fabric/<file>.py`` layout is preserved for backwards compatibility
but deprecated; new code should import from the top-level ``fabric``
namespace.

Importing this module emits a single DeprecationWarning. Individual
symbols continue to work; only their import path is deprecated.
"""
from __future__ import annotations

import warnings as _warnings

from fabric.ipc import TelemetryEnvelope, StitchZMQTelemetryBus  # noqa: F401
from fabric.routing import (  # noqa: F401
    DAGNode, DAGExecutionPlan, QCTRouteDecision, QCTHybridRouter,
)
from fabric.discovery import (  # noqa: F401
    DiscoveredFabricNode, ClusterTopologySnapshot, CrossPlatformNodeDiscovery,
)

_warnings.warn(
    "`loom.fabric` is deprecated; use the top-level `fabric` package "
    "(`fabric.ipc`, `fabric.routing`, `fabric.discovery`). The 46-file "
    "flat layout in `loom/fabric/` is preserved for one minor release.",
    DeprecationWarning,
    stacklevel=2,
)

__version__ = "0.2.0"

__all__ = [
    "TelemetryEnvelope",
    "StitchZMQTelemetryBus",
    "DAGNode",
    "DAGExecutionPlan",
    "QCTRouteDecision",
    "QCTHybridRouter",
    "DiscoveredFabricNode",
    "ClusterTopologySnapshot",
    "CrossPlatformNodeDiscovery",
]
'''
    (LOOM_FABRIC / "__init__.py").write_text(shim, encoding="utf-8")
    subprocess.run(["git", "add", str((LOOM_FABRIC / "__init__.py").relative_to(ROOT))],
                   cwd=ROOT, capture_output=True, text=True)
    print("installed loom/fabric/__init__.py as a deprecation shim")
    return 0


if __name__ == "__main__":
    sys.exit(main())
