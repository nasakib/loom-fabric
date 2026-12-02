"""Tests for local environment awareness."""

from __future__ import annotations

from loom.harness.environment import EnvironmentSnapshot, GpuInfo, parse_nvidia_smi, pick_model, render


def test_parse_nvidia_smi():
    text = "NVIDIA GeForce RTX 3060, 12288, 9000, 42, 61\n"
    gpus = parse_nvidia_smi(text)
    assert len(gpus) == 1
    assert gpus[0].name.startswith("NVIDIA")
    assert gpus[0].free_mb == 3288
    assert gpus[0].utilization_pct == 42


def test_parse_nvidia_smi_ignores_garbage():
    assert parse_nvidia_smi("not a gpu line\n") == []


def test_pick_model_prefers_loaded_then_small_on_low_vram():
    assert pick_model(["llama3.3:70b", "qwen2.5-coder:7b"], 4000, ["loom-sovereign-fast:latest"]) == "loom-sovereign-fast:latest"
    assert pick_model(["llama3.3:70b", "qwen2.5-coder:7b"], 4000, []) == "qwen2.5-coder:7b"
    assert pick_model([], 12000, []) is None


def test_render_contains_core_fields(tmp_path):
    snap = EnvironmentSnapshot(
        timestamp="2026-12-01 12:00",
        cwd=str(tmp_path),
        os_name="Windows 11",
        python="3.11.9",
        gpus=[GpuInfo("RTX 3060", 12288, 9000, 3288, 42, 61)],
        cpu_cores=16,
        ram_total_mb=40000,
        ram_available_mb=12000,
        ollama_online=True,
        models=["qwen2.5:7b"],
        gateway_online=True,
        suggested_model="qwen2.5:7b",
    )
    text = render(snap)
    assert "RTX 3060" in text
    assert str(tmp_path) in text
    assert "gateway" in text
    assert "suggested" in text
