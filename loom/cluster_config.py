"""Cluster topology, loaded from configuration instead of hardcoded addresses.

Resolution order for the topology file:

1. ``LOOM_CLUSTER_CONFIG`` (absolute path)
2. ``$LOOM_HOME/cluster.json``
3. ``<repo>/cluster.json`` (gitignored; see ``cluster.example.json``)

With no file, the fabric is a single node on loopback: no peers, no discovery
timeouts, no assumptions about anyone's network.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from loom.paths import repo_path, state_path

DEFAULT_PORTS: Dict[str, int] = {
    "dashboard": 8087,
    "gateway": 8002,
    "ollama": 11434,
    "stitch_bridge": 5555,
}

DEFAULT_TOPOLOGY: Dict[str, Any] = {
    "cluster_name": "loom-local",
    "environment": "development",
    "topology": {
        "local": {
            "name": "local",
            "role": "hybrid",
            "ip_wire": "127.0.0.1",
            "ports": dict(DEFAULT_PORTS),
            "models": [],
        }
    },
    "routing_policy": {
        "delegator_node": "local",
        "compute_node": "local",
        "keep_alive_seconds": -1,
        "max_context_window": 32768,
    },
}


def config_candidates() -> List[Path]:
    candidates: List[Path] = []
    override = os.environ.get("LOOM_CLUSTER_CONFIG", "").strip()
    if override:
        candidates.append(Path(override).expanduser())
    candidates.append(state_path("cluster.json"))
    candidates.append(repo_path("cluster.json"))
    return candidates


def load() -> Dict[str, Any]:
    """Returns the cluster topology, falling back to a single local node."""
    for candidate in config_candidates():
        try:
            if candidate.is_file():
                data = json.loads(candidate.read_text(encoding="utf-8-sig"))
                if isinstance(data, dict):
                    return data
        except (OSError, ValueError):
            continue
    return json.loads(json.dumps(DEFAULT_TOPOLOGY))


def nodes(config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    return dict((config or load()).get("topology") or {})


def node(name: str, config: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    return nodes(config).get(name)


def host(
    name: str,
    default: str = "127.0.0.1",
    config: Optional[Dict[str, Any]] = None,
    key: Optional[str] = None,
) -> str:
    """Address of a named node; ``default`` when it is unknown or unset."""
    entry = node(name, config) or {}
    keys = (key,) if key else ("ip_wire", "ip", "host", "ip_tailscale")
    for field_name in keys:
        value = entry.get(field_name)
        if value:
            return str(value)
    return default


def hosts(name: str, config: Optional[Dict[str, Any]] = None) -> List[str]:
    """Every configured address for a node, in preference order."""
    entry = node(name, config) or {}
    result: List[str] = []
    for field_name in ("ip_wire", "ip", "host", "ip_tailscale"):
        value = entry.get(field_name)
        if value and str(value) not in result:
            result.append(str(value))
    return result


def endpoints(
    port: int,
    names: Sequence[str] = ("node1", "node2"),
    include_loopback: bool = True,
) -> List[str]:
    """Candidate ``http://host:port`` URLs, loopback first, deduplicated."""
    urls: List[str] = [f"http://127.0.0.1:{port}"] if include_loopback else []
    for name in names:
        for address in hosts(name):
            url = f"http://{address}:{port}"
            if url not in urls:
                urls.append(url)
    return urls


def port(name: str, kind: str = "dashboard") -> int:
    entry = node(name) or {}
    return int((entry.get("ports") or {}).get(kind, DEFAULT_PORTS.get(kind, 0)))


def is_single_node(config: Optional[Dict[str, Any]] = None) -> bool:
    return len(nodes(config)) <= 1


def peer_hosts(config: Optional[Dict[str, Any]] = None) -> List[str]:
    """Addresses of every node except the local one."""
    topology = nodes(config)
    local = (config or load()).get("routing_policy", {}).get("delegator_node")
    result = []
    for name, entry in topology.items():
        if name == local:
            continue
        for key in ("ip_wire", "ip", "host", "ip_tailscale"):
            if entry.get(key):
                result.append(str(entry[key]))
                break
    return result
