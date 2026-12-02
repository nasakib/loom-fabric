"""Access-control contract for the dashboard and gateway."""

import os

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from loom import security

REMOTE = ("10.1.2.3", 50000)
LOCAL = ("127.0.0.1", 50000)


@pytest.fixture(autouse=True)
def isolated_home(tmp_path, monkeypatch):
    monkeypatch.setenv("LOOM_HOME", str(tmp_path))
    monkeypatch.setattr(security, "REPO_ROOT", tmp_path / "repo")
    monkeypatch.delenv("LOOM_MASTER_TOKEN", raising=False)
    monkeypatch.setenv("LOOM_TRUST_LOOPBACK", "1")
    yield


def _client(client_addr):
    app = FastAPI()
    app.add_middleware(security.TokenGuardMiddleware)

    @app.get("/health")
    def health():
        return {"ok": True}

    @app.get("/api/private")
    def private():
        return {"ok": True}

    return TestClient(app, client=client_addr)


def test_non_loopback_without_token_is_rejected():
    assert _client(REMOTE).get("/api/private").status_code == 401


def test_non_loopback_with_bearer_token_is_allowed():
    token = security.ensure_token()
    response = _client(REMOTE).get("/api/private", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200


def test_non_loopback_with_fabric_header_is_allowed():
    token = security.ensure_token()
    response = _client(REMOTE).get("/api/private", headers={"X-Fabric-Token": token})
    assert response.status_code == 200


def test_wrong_token_is_rejected():
    security.ensure_token()
    assert _client(REMOTE).get("/api/private", headers={"X-Fabric-Token": "nope"}).status_code == 401


def test_health_is_exempt():
    assert _client(REMOTE).get("/health").status_code == 200


def test_loopback_is_trusted_by_default():
    assert _client(LOCAL).get("/api/private").status_code == 200


def test_loopback_can_be_untrusted(monkeypatch):
    monkeypatch.setenv("LOOM_TRUST_LOOPBACK", "0")
    assert _client(LOCAL).get("/api/private").status_code == 401


def test_ensure_token_creates_a_stable_private_file():
    first = security.ensure_token()
    second = security.ensure_token()
    assert first == second and len(first) > 20
    assert security.token_path().is_file()
    if os.name != "nt":
        assert (security.token_path().stat().st_mode & 0o077) == 0


def test_cors_origins_never_include_a_wildcard(monkeypatch):
    monkeypatch.setenv("LOOM_CORS_ORIGINS", "https://console.example.com")
    origins = security.cors_origins()
    assert "*" not in origins
    assert "https://console.example.com" in origins


def test_exposure_notice_only_for_non_loopback():
    assert security.exposure_notice("127.0.0.1") == ""
    assert security.exposure_notice("0.0.0.0")
    assert security.token_path().is_file()
