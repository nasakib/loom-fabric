"""Non-intrusive probes for rehearsal on your own lab network.

Deliberately limited: TCP connect checks, HTTP response headers, TLS certificate
metadata. No exploitation, no payloads, no credential guessing, no persistence.
Everything goes through ``Scope.require`` before a socket is opened.
"""

from __future__ import annotations

import socket
import ssl
import time
import urllib.error
import urllib.request
from typing import Dict, List, Sequence

from loom.redteam.scope import AuditLog, Scope

DEFAULT_PORTS: Sequence[int] = (22, 53, 80, 443, 445, 3389, 5900, 8080, 8087, 11434)


def tcp_probe(host: str, port: int, timeout: float = 0.8) -> Dict[str, object]:
    started = time.monotonic()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return {"host": host, "port": port, "open": True, "ms": round((time.monotonic() - started) * 1000, 1)}
    except OSError as exc:
        return {"host": host, "port": port, "open": False, "error": type(exc).__name__}


def http_headers(url: str, timeout: float = 3.0) -> Dict[str, object]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            headers = {k.lower(): v for k, v in response.headers.items()}
            return {"url": url, "status": response.status, "server": headers.get("server", "")}
    except (urllib.error.URLError, OSError, ValueError) as exc:
        return {"url": url, "status": None, "error": type(exc).__name__}


def tls_certificate(host: str, port: int = 443, timeout: float = 3.0) -> Dict[str, object]:
    context = ssl.create_default_context()
    try:
        with socket.create_connection((host, port), timeout=timeout) as raw:
            with context.wrap_socket(raw, server_hostname=host) as tls:
                cert = tls.getpeercert() or {}
                return {
                    "host": host,
                    "port": port,
                    "subject": dict(x[0] for x in cert.get("subject", ())),
                    "issuer": dict(x[0] for x in cert.get("issuer", ())),
                    "expires": cert.get("notAfter", ""),
                }
    except (ssl.SSLError, OSError, ValueError) as exc:
        return {"host": host, "port": port, "error": type(exc).__name__}


def scan(
    scope: Scope,
    targets: Sequence[str],
    ports: Sequence[int] = DEFAULT_PORTS,
    dry_run: bool = True,
    delay: float = 0.05,
    audit: AuditLog | None = None,
) -> List[Dict[str, object]]:
    """Runs a connect scan. ``dry_run`` returns the plan without opening sockets."""
    scope.validate()
    plan: List[Dict[str, object]] = []
    for target in targets:
        scope.require(target)
        for port in ports:
            plan.append({"host": target, "port": int(port)})

    if audit:
        audit.record(
            "scan.planned",
            scope=scope.name,
            acknowledged_by=scope.acknowledged_by,
            targets=list(targets),
            ports=[int(p) for p in ports],
            dry_run=dry_run,
            operations=len(plan),
        )
    if dry_run:
        return plan

    results: List[Dict[str, object]] = []
    for item in plan:
        result = tcp_probe(str(item["host"]), int(item["port"]))
        results.append(result)
        if audit:
            audit.record("scan.probe", **result)
        if delay:
            time.sleep(delay)
    return results
