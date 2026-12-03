"""Dependency-free OpenMetrics for the fabric gateway."""

from __future__ import annotations

import threading
import time
from typing import Dict

import psutil
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from loom import cluster_config

_lock = threading.Lock()
_started = time.time()
_requests_total = 0
_errors_total = 0
_latency_seconds = 0.0
_in_flight = 0


class MetricsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        global _requests_total, _errors_total, _latency_seconds, _in_flight
        with _lock:
            _in_flight += 1
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            with _lock:
                _in_flight -= 1
                _requests_total += 1
                _errors_total += 1
                _latency_seconds += time.perf_counter() - started
            raise
        with _lock:
            _in_flight -= 1
            _requests_total += 1
            _errors_total += 1 if response.status_code >= 500 else 0
            _latency_seconds += time.perf_counter() - started
        return response


def _line(name: str, value: float, help_text: str, kind: str = "gauge") -> str:
    return f"# HELP {name} {help_text}\n# TYPE {name} {kind}\n{name} {value}\n"


def render() -> str:
    """Return a Prometheus/OpenMetrics-compatible text exposition."""
    with _lock:
        requests = _requests_total
        errors = _errors_total
        latency = _latency_seconds
        in_flight = _in_flight
    memory = psutil.virtual_memory()
    cpus = psutil.cpu_count(logical=True) or 0
    nodes = cluster_config.nodes()
    lines = [
        _line("loom_fabric_up", 1, "Whether the gateway is running."),
        _line("loom_fabric_uptime_seconds", round(time.time() - _started, 3), "Gateway uptime in seconds."),
        _line("loom_fabric_requests_total", requests, "Requests handled by the gateway.", "counter"),
        _line("loom_fabric_errors_total", errors, "Requests that returned a server error.", "counter"),
        _line("loom_fabric_request_latency_seconds_total", round(latency, 6), "Total request handling time.", "counter"),
        _line("loom_fabric_requests_in_flight", in_flight, "Requests currently being handled."),
        _line("loom_fabric_nodes", len(nodes), "Configured fabric nodes."),
        _line("loom_fabric_cpu_count", cpus, "Logical CPUs visible to the gateway."),
        _line("loom_fabric_memory_bytes", memory.total, "Total physical memory."),
        _line("loom_fabric_memory_available_bytes", memory.available, "Available physical memory."),
    ]
    for name, entry in nodes.items():
        role = str(entry.get("role", "unknown")).replace('"', "'")
        host = str(entry.get("ip_wire") or entry.get("ip") or "127.0.0.1").replace('"', "'")
        lines.append(f'loom_fabric_node_info{{node="{name}",role="{role}",host="{host}"}} 1\n')
    return "".join(lines)


def reset() -> None:
    """Reset counters; intended for tests only."""
    global _requests_total, _errors_total, _latency_seconds, _in_flight, _started
    with _lock:
        _requests_total = _errors_total = _in_flight = 0
        _latency_seconds = 0.0
        _started = time.time()
