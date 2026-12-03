"""Auto-start contract: clients never ask the user to start the fabric."""

import pytest

from loom import autostart


class FakeProcess:
    pid = 4242

    def __init__(self):
        self.terminated = False

    def poll(self):
        return None

    def terminate(self):
        self.terminated = True


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("LOOM_HOME", str(tmp_path))
    monkeypatch.setattr(autostart, "state_path", lambda *parts: tmp_path.joinpath(*parts))
    yield


def test_healthy_server_is_reused_without_spawning(monkeypatch):
    autostart.write_state({"port": 8087, "pid": 1})
    monkeypatch.setattr(autostart, "healthy", lambda port, host=autostart.HOST: True)
    monkeypatch.setattr(autostart, "_spawn", lambda port: pytest.fail("must not spawn"))

    state = autostart.ensure_fabric()
    assert state["port"] == 8087


def test_unhealthy_state_spawns_and_records(monkeypatch):
    calls = []
    monkeypatch.setattr(autostart, "healthy", lambda port, host=autostart.HOST: False)
    monkeypatch.setattr(autostart, "port_open", lambda port, host=autostart.HOST: False)
    monkeypatch.setattr(autostart, "_spawn", lambda port: calls.append(port) or FakeProcess())
    monkeypatch.setattr(autostart, "_wait_for_health", lambda port, timeout, process=None: True)

    state = autostart.ensure_fabric()
    assert calls == [8087]
    assert state["pid"] == 4242
    assert autostart.read_state()["port"] == 8087


def test_busy_port_is_skipped(monkeypatch):
    monkeypatch.setattr(autostart, "healthy", lambda port, host=autostart.HOST: False)
    monkeypatch.setattr(
        autostart, "port_open", lambda port, host=autostart.HOST: port in (8087, 8088)
    )
    monkeypatch.setattr(autostart, "_spawn", lambda port: FakeProcess())
    monkeypatch.setattr(autostart, "_wait_for_health", lambda port, timeout, process=None: True)

    state = autostart.ensure_fabric()
    assert state["port"] == 8089


def test_failure_raises_with_log_path(monkeypatch):
    monkeypatch.setattr(autostart, "healthy", lambda port, host=autostart.HOST: False)
    monkeypatch.setattr(autostart, "port_open", lambda port, host=autostart.HOST: False)
    monkeypatch.setattr(autostart, "_spawn", lambda port: FakeProcess())
    monkeypatch.setattr(autostart, "_wait_for_health", lambda port, timeout, process=None: False)

    with pytest.raises(autostart.FabricStartError) as excinfo:
        autostart.ensure_fabric(timeout=0.1)
    assert excinfo.value.log_path.name == "fabric.log"


def test_fabric_url_defaults_to_loopback():
    assert autostart.fabric_url({}) == "http://127.0.0.1:8087"
    assert autostart.fabric_url({"port": 9000}) == "http://127.0.0.1:9000"


def test_stop_clears_state():
    autostart.write_state({"port": 8087, "pid": 1})
    autostart.stop_fabric()
    assert autostart.read_state() == {}
