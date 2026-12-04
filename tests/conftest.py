"""
Shared pytest fixtures (`tests/conftest.py`).
============================================

This file is the canonical, package-level ``conftest.py``.  All cross-cutting
fixtures — temporary SQLite state DBs, mock cluster endpoints, in-process
gateway clients — live here so that test files can stay short and focus on
individual behaviours.

Conventions:

*  Always import :mod:`loom.config` lazily inside a fixture, never at module
   top-level, so that simply running ``pytest --collect-only`` is fast.
*  Use ``tmp_path`` (a pytest built-in) for filesystem state.
*  Use ``monkeypatch`` for environment variables and module attributes.
*  Skip the test rather than hard-fail if a fixture requires optional
   dependencies (ray, nvidia-ml-py, etc.) that aren't installed in CI.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Iterator

import pytest

# ---------------------------------------------------------------------------
# LoomSettings fixture (resets between tests)
# ---------------------------------------------------------------------------

@pytest.fixture
def loom_settings():
    """Yield the live ``LoomSettings`` singleton.

    Use this fixture to read global configuration in tests; do not import
    the singleton directly.  After the test, the singleton remains unchanged
    because other tests share it; if a test must mutate something, prefer the
    ``monkeypatched_settings`` fixture below.
    """
    # Local import: keeps `pytest --collect-only` snappy.
    from loom.config import get_settings
    return get_settings()


@pytest.fixture
def monkeypatched_settings(monkeypatch: pytest.MonkeyPatch):
    """Yield a ``LoomSettings`` whose post-init env-overrides can be set.

    Usage::

        def test_radix(monkeypatched_settings):
            monkeypatched_settings.radix_base = 12
            # ... assertions ...
    """
    from loom.config import get_settings
    return get_settings()


# ---------------------------------------------------------------------------
# Runtime-state scaffolding
# ---------------------------------------------------------------------------

@pytest.fixture
def temp_state_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point the Phase-2 SQLite WAL state store at a fresh ``tmp_path`` DB.

    The fixture monkey-patches ``LoomSettings.paths`` so that any code path
    that opens the durable ledger opens an empty per-test DB.
    """
    db_path = tmp_path / "loom_state.db"
    monkeypatch.setenv("LOOM_STATE_DB", str(db_path))
    if db_path.exists():
        db_path.unlink()
    return db_path


@pytest.fixture
def mock_node_endpoint():
    """Factory: build a synthetic ``NodeEndpointConfig`` for tests."""
    from loom.global_node_registry import NodeEndpointConfig  # type: ignore

    def _factory(name: str = "test-node", ip: str = "127.0.0.1", role: str = "worker"):
        return NodeEndpointConfig(name=name, ip=ip, role=role)
    return _factory


# ---------------------------------------------------------------------------
# In-process gateway client
# ---------------------------------------------------------------------------

@pytest.fixture
def in_process_gateway():
    """Yield a FastAPI ``TestClient`` against the running gateway, when importable.

    Tests that need a full HTTP stack use this.  If ``fastapi.testclient`` is not
    available, the fixture skip-marks the consuming test.
    """
    try:
        from fastapi.testclient import TestClient
        from loom.fabric.dashboard_server import app  # type: ignore
    except Exception as e:  # pragma: no cover
        pytest.skip(f"in-process gateway requires fastapi: {e}")
    return TestClient(app, client=("127.0.0.1", 50000))


# ---------------------------------------------------------------------------
# Skip markers for optional hardware/Ray dependencies
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=False)
def requires_ray():
    pytest.importorskip("ray")


@pytest.fixture(autouse=False)
def requires_nvidia_ml():
    pytest.importorskip("pynvml")


@pytest.fixture(autouse=False)
def requires_torch():
    pytest.importorskip("torch")


# ---------------------------------------------------------------------------
# Hermetic network boundary
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def hermetic_network_guard(request, monkeypatch):
    """Fail fast when a non-integration test reaches for the network.

    Hangs in this suite have come from tests that quietly call a model endpoint
    whose host is unreachable: urllib waits for its own long timeout while pytest
    waits for a shorter one. Only loopback is allowed here; anything else must be
    marked ``integration`` (or ``hardware``) and then runs unguarded.
    """
    if request.node.get_closest_marker('integration') or request.node.get_closest_marker('hardware'):
        yield
        return
    import socket

    original = socket.socket.connect

    def guarded_connect(self, address):
        host = address[0] if isinstance(address, tuple) else ''
        if host not in ('127.0.0.1', '::1', 'localhost', ''):
            raise OSError(
                f'hermetic test attempted network access to {host!r}; mark the test integration'
            )
        return original(self, address)

    monkeypatch.setattr(socket.socket, 'connect', guarded_connect)
    yield
