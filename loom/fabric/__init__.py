"""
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

__version__ = "0.3.0"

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
