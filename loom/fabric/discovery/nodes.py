"""Measured fabric node discovery.

Only the local machine's hardware is probed. Remote nodes come from the cluster
configuration and report zero free VRAM unless it has been measured; this module
never invents devices, memory, ports or platforms.
"""

from __future__ import annotations

import platform
import socket
import time
from typing import List, Literal, Tuple

from pydantic import BaseModel, ConfigDict, Field

from loom import cluster_config
from loom.stitch.profiler import HardwareProfiler

PlatformFamily = Literal["Windows", "WSL2", "macOS", "Linux", "ClothOS-RISCV", "Unknown"]


class DiscoveredFabricNode(BaseModel):
    """Immutable descriptor of a discovered node in the Fabric compute pool."""

    model_config = ConfigDict(frozen=True)

    node_id: str = Field(..., description="Logical node identifier.")
    ip_address: str = Field(..., description="Configured node address.")
    platform_family: PlatformFamily = Field(..., description="Operating system / ISA family.")
    architecture: str = Field(..., description="CPU and accelerator architecture.")
    role: Literal["head_orchestrator", "gpu_worker", "wsl_bridge", "riscv_enclave"] = Field(
        ..., description="Cluster role."
    )
    total_vram_mb: int = Field(..., ge=0, description="Measured or configured accelerator VRAM in MB.")
    free_vram_mb: int = Field(..., ge=0, description="Measured available VRAM; zero when unknown.")
    online_ports: Tuple[int, ...] = Field(default_factory=tuple, description="Reachable Fabric TCP ports.")
    status: Literal["ONLINE", "STANDBY", "OFFLINE"] = Field(..., description="Current health status.")


class ClusterTopologySnapshot(BaseModel):
    """Immutable snapshot of the configured Fabric node pool."""

    model_config = ConfigDict(frozen=True)

    snapshot_epoch: float = Field(..., description="UTC timestamp of discovery scan.")
    total_cluster_vram_mb: int = Field(..., ge=0)
    free_cluster_vram_mb: int = Field(..., ge=0)
    nodes: Tuple[DiscoveredFabricNode, ...] = Field(...)


class CrossPlatformNodeDiscovery:
    """Reports local measured hardware and configured peers without fabrication."""

    @staticmethod
    def _probe_port(host: str, port: int, timeout: float = 0.25) -> bool:
        try:
            with socket.create_connection((host, port), timeout=timeout):
                return True
        except OSError:
            return False

    @staticmethod
    def _platform_family() -> PlatformFamily:
        system = platform.system()
        if system == "Darwin":
            return "macOS"
        if system == "Linux":
            return "Linux"
        if system == "Windows":
            return "Windows"
        return "Unknown"

    def discover_all(self, probe_network: bool = True) -> ClusterTopologySnapshot:
        config = cluster_config.load()
        entries = cluster_config.nodes(config)
        delegator = str((config.get("routing_policy") or {}).get("delegator_node") or "")
        hostname = socket.gethostname().lower()

        local_name = next(
            (name for name, entry in entries.items() if str(entry.get("name", "")).lower() == hostname),
            delegator if delegator in entries else next(iter(entries), "local"),
        )
        profile = HardwareProfiler().build_node_profile()
        local_total = sum(g.total_vram_mb for g in profile.gpus)
        local_free = sum(g.free_vram_mb for g in profile.gpus)
        gpu_names = ", ".join(g.name for g in profile.gpus) or "CPU only"
        architecture = f"{platform.machine() or 'unknown'} ({gpu_names})"

        result: List[DiscoveredFabricNode] = []
        for name, entry in entries.items():
            is_local = name == local_name
            ip_address = cluster_config.host(name, config=config)
            ports: List[int] = []
            if probe_network:
                target = "127.0.0.1" if is_local else ip_address
                for port in sorted(set((entry.get("ports") or {}).values())):
                    if isinstance(port, int) and self._probe_port(target, port):
                        ports.append(port)

            if is_local:
                total_vram, free_vram = local_total, local_free
                family = self._platform_family()
                node_architecture = architecture
                status = "ONLINE"
            else:
                compute = entry.get("compute") or {}
                total_vram = int(float(compute.get("vram_gb", 0) or 0) * 1024)
                free_vram = 0  # Unknown remote capacity is not available capacity.
                configured_family = entry.get("platform_family")
                family = configured_family if configured_family in PlatformFamily.__args__ else "Unknown"
                node_architecture = str(compute.get("architecture") or "unknown")
                status = "ONLINE" if ports else "OFFLINE"

            result.append(
                DiscoveredFabricNode(
                    node_id=str(entry.get("name") or name),
                    ip_address=ip_address,
                    platform_family=family,
                    architecture=node_architecture,
                    role="head_orchestrator" if name == delegator else "gpu_worker",
                    total_vram_mb=total_vram,
                    free_vram_mb=free_vram,
                    online_ports=tuple(ports),
                    status=status,
                )
            )

        return ClusterTopologySnapshot(
            snapshot_epoch=time.time(),
            total_cluster_vram_mb=sum(node.total_vram_mb for node in result),
            free_cluster_vram_mb=sum(node.free_vram_mb for node in result),
            nodes=tuple(result),
        )
