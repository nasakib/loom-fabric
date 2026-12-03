"""Fabric mesh surface: IPC, routing, and node discovery.

Everything importable lives under ``loom``: this module re-exports the mesh
primitives from ``loom.fabric.ipc``, ``loom.fabric.routing`` and
``loom.fabric.discovery`` so a single package root covers the project.
"""
from __future__ import annotations

from loom.fabric.discovery import (  # noqa: F401
    ClusterTopologySnapshot,
    CrossPlatformNodeDiscovery,
    DiscoveredFabricNode,
)
from loom.fabric.ipc import StitchZMQTelemetryBus, TelemetryEnvelope  # noqa: F401
from loom.fabric.routing import (  # noqa: F401
    DAGExecutionPlan,
    DAGNode,
    QCTHybridRouter,
    QCTRouteDecision,
)

__version__ = "1.0.0rc1"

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
