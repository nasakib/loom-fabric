"""Cluster topology loading: single node unless configured otherwise."""

import json

import pytest

from loom import cluster_config


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("LOOM_HOME", str(tmp_path))
    monkeypatch.delenv("LOOM_CLUSTER_CONFIG", raising=False)
    monkeypatch.setattr(cluster_config, "repo_path", lambda *parts: tmp_path.joinpath(*parts))
    yield


def test_default_is_one_loopback_node():
    config = cluster_config.load()
    assert cluster_config.is_single_node(config)
    assert cluster_config.host("local", config=config) == "127.0.0.1"
    assert cluster_config.peer_hosts(config) == []
    assert cluster_config.port("local", "dashboard") == 8087


def test_unknown_node_falls_back_to_loopback():
    assert cluster_config.host("does-not-exist") == "127.0.0.1"


def test_configured_topology_is_used(tmp_path, monkeypatch):
    path = tmp_path / "cluster.json"
    path.write_text(
        json.dumps(
            {
                "topology": {
                    "head": {"ip_wire": "10.0.0.1", "ports": {"dashboard": 9000}},
                    "worker": {"ip_wire": "10.0.0.2"},
                },
                "routing_policy": {"delegator_node": "head"},
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("LOOM_CLUSTER_CONFIG", str(path))

    config = cluster_config.load()
    assert not cluster_config.is_single_node(config)
    assert cluster_config.host("worker", config=config) == "10.0.0.2"
    assert cluster_config.peer_hosts(config) == ["10.0.0.2"]
    assert cluster_config.port("head", "dashboard") == 9000


def test_corrupt_config_falls_back_to_defaults(tmp_path, monkeypatch):
    path = tmp_path / "cluster.json"
    path.write_text("{not json", encoding="utf-8")
    monkeypatch.setenv("LOOM_CLUSTER_CONFIG", str(path))
    assert cluster_config.is_single_node()
