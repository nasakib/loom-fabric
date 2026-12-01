"""Tests for the shared backend resolver used by non-harness Loom components."""

from __future__ import annotations

import json
from pathlib import Path

from loom.backend import active_model, load_backend, ollama_base_url


def _write(path: Path, payload: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _profile(tmp_path: Path, active: str = "ryzen") -> Path:
    return _write(
        tmp_path / "harness.json",
        {
            "provider": active,
            "providers": {
                "ryzen": {
                    "type": "ollama",
                    "base_url": "http://100.74.98.21:11434",
                    "model": "qwen2.5-coder:7b",
                },
                "cloud": {
                    "type": "openai",
                    "base_url": "https://openrouter.ai/api/v1",
                    "model": "qwen/qwen3-coder-30b-a3b-instruct",
                },
            },
        },
    )


def test_live_registry_wins(tmp_path, monkeypatch):
    monkeypatch.setenv("LOOM_HARNESS_CONFIG", str(_profile(tmp_path)))
    backend = load_backend()
    assert backend["provider"] == "ryzen"
    assert backend["base_url"] == "http://100.74.98.21:11434"
    assert ollama_base_url() == "http://100.74.98.21:11434"


def test_openai_backend_does_not_claim_ollama(tmp_path, monkeypatch):
    monkeypatch.setenv("LOOM_HARNESS_CONFIG", str(_profile(tmp_path, active="cloud")))
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    assert ollama_base_url() == "http://127.0.0.1:11434"
    assert active_model() == "qwen/qwen3-coder-30b-a3b-instruct"


def test_published_snapshot_can_be_preferred(tmp_path):
    snapshot = _write(
        tmp_path / "backend.json",
        {
            "provider": "ryzen",
            "type": "ollama",
            "base_url": "http://100.74.98.21:11434",
            "model": "qwen2.5-coder:7b",
        },
    )
    backend = load_backend(snapshot, prefer_published=True)
    assert backend["provider"] == "ryzen"
    assert backend["model"] == "qwen2.5-coder:7b"
