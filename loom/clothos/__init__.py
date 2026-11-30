"""
ClothOS Agentic Operating System Kernel (`loom/clothos/__init__.py`).
=====================================================================

The ClothOS subsystem was reorganized into sub-packages. The historical
flat public API (``from loom.clothos import X``) is preserved by a
*lazy* facade in :mod:`loom.clothos._compat`: ``__getattr__`` resolves
public symbols on first access, after the rest of the import graph
has finished loading. **Importing from the canonical sub-package paths
(``loom.clothos.kernel.fs``, ``loom.clothos.agent.cli``, …) is
preferred.**
"""
from __future__ import annotations

__version__ = "0.2.0"

from loom.clothos import _compat

# Re-export the resolver so user code can ask "where is the canonical
# location of this symbol?" if needed.
resolve = _compat.resolve
canonical_path = _compat.canonical_path

__all__ = _compat.__all__


def __getattr__(name: str):
    # Defer to the lazy resolver. Imports from the canonical location
    # are emitted only on attribute access, breaking the eager cascade
    # that previously caused circular-import failures at import time.
    return _compat.resolve(name)
