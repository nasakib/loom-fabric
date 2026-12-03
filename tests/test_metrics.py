"""OpenMetrics output and request accounting."""

from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.responses import PlainTextResponse

from loom import metrics


def test_metrics_include_fabric_and_node_data():
    metrics.reset()
    text = metrics.render()
    assert "loom_fabric_up 1" in text
    assert "loom_fabric_nodes" in text
    assert "loom_fabric_memory_available_bytes" in text
    assert "loom_fabric_node_info{node=" in text


def test_middleware_counts_requests_and_latency():
    metrics.reset()
    app = FastAPI()
    app.add_middleware(metrics.MetricsMiddleware)

    @app.get("/ok")
    def ok():
        return {"ok": True}

    client = TestClient(app, client=("127.0.0.1", 50000))
    assert client.get("/ok").status_code == 200
    text = metrics.render()
    assert "loom_fabric_requests_total 1" in text
    assert "loom_fabric_requests_in_flight 0" in text
    assert "loom_fabric_request_latency_seconds_total" in text


def test_dashboard_health_alias_and_metrics_are_available():
    from loom.fabric.dashboard_server import app

    client = TestClient(app, client=("127.0.0.1", 50000))
    assert client.get("/health").status_code == 200
    assert "loom_fabric_up 1" in client.get("/metrics").text


def test_middleware_counts_server_errors():
    metrics.reset()
    app = FastAPI()
    app.add_middleware(metrics.MetricsMiddleware)

    @app.get("/error")
    def error():
        raise RuntimeError("test error")

    client = TestClient(app, raise_server_exceptions=False)
    assert client.get("/error").status_code == 500
    assert "loom_fabric_errors_total 1" in metrics.render()
    assert "loom_fabric_requests_in_flight 0" in metrics.render()
