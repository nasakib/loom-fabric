"""Tests for the portable accelerator discovery + runner-planning layer.

These are hardware-agnostic: the logic is tested against synthetic devices, and
``discover()`` is only smoke-tested (it must run and be JSON-serialisable even on
a GPU-less CI runner).
"""

from __future__ import annotations

from loom.hardware.discovery import (
    ClusterDiscovery,
    DeviceCapability,
    HostInfo,
    RiscVCapability,
    TpuCapability,
    discover,
    validate_backends,
)
from loom.hardware.runner_plan import RunnerPlan, plan_model


def _synthetic_discovery(cuda_free_mb: int = 11000) -> ClusterDiscovery:
    nvidia = DeviceCapability(
        index=0,
        name="NVIDIA GeForce RTX 3060",
        vendor="NVIDIA",
        arch="8.6",
        total_memory_mb=12288,
        free_memory_mb=cuda_free_mb,
        is_primary_display=True,
    )
    m = validate_backends(
        vendor="NVIDIA", name="NVIDIA GeForce RTX 3060", arch="8.6",
        total_mb=12288, free_mb=cuda_free_mb, is_primary_display=True,
    )
    nvidia.validated_backends = m["validated_backends"]
    nvidia.compute_backends = m["compute_backends"]
    nvidia.usable_memory_mb = m["usable_memory_mb"]
    nvidia.notes = m["notes"]

    polaris = DeviceCapability(
        index=1,
        name="AMD Radeon RX 580 2048SP",
        vendor="AMD",
        arch="GCN 4.0 / gfx803",
        total_memory_mb=8192,
        free_memory_mb=7000,
        is_primary_display=False,
    )
    pm = validate_backends(
        vendor="AMD", name="AMD Radeon RX 580 2048SP", arch="GCN 4.0 / gfx803",
        total_mb=8192, free_mb=7000, is_primary_display=False,
    )
    polaris.validated_backends = pm["validated_backends"]
    polaris.compute_backends = pm["compute_backends"]
    polaris.usable_memory_mb = pm["usable_memory_mb"]
    polaris.notes = pm["notes"]

    return ClusterDiscovery(
        node_name="test-node",
        host=HostInfo(hostname="test", os="Windows 11", machine="amd64",
                      cpu_model="test", cpu_physical=8, cpu_logical=16,
                      ram_total_mb=40000, ram_available_mb=20000),
        devices=[nvidia, polaris],
        riscv=RiscVCapability(detected=False, machine="amd64"),
        tpus=[TpuCapability(detected=False)],
    )


def test_backend_matrix_marks_polaris_as_compute_only():
    m = validate_backends("AMD", "AMD Radeon RX 580 2048SP", "GCN 4.0 / gfx803",
                          8192, 7000, False)
    assert m["validated_backends"] == []            # no LLM tensor backend
    assert "opencl" in m["compute_backends"]        # but OpenCL compute works


def test_backend_matrix_validates_cuda_on_nvidia():
    m = validate_backends("NVIDIA", "GeForce RTX 3060", "8.6", 12288, 11000, True)
    assert "cuda" in m["validated_backends"]
    assert m["usable_memory_mb"]["cuda"] > 0


def test_bucket_order_fast_before_sovereign():
    assert plan_model("loom-sovereign-fast", _synthetic_discovery()).bucket == "fast"
    assert plan_model("loom-sovereign", _synthetic_discovery()).bucket == "sovereign"
    assert plan_model("loom-sovereign-70b", _synthetic_discovery()).bucket == "70b"
    assert plan_model("loom-coder", _synthetic_discovery()).bucket == "coder"


def test_small_model_fits_on_cuda_uses_ollama():
    p = plan_model("loom-sovereign-fast", _synthetic_discovery(cuda_free_mb=11000))
    assert p.weight_gb == 4.8
    assert p.runner == "ollama"
    assert p.backend == "cuda"
    assert p.spill == "none"


def test_large_model_spills_to_head():
    p = plan_model("loom-sovereign", _synthetic_discovery(cuda_free_mb=11000),
                   head_ip="192.168.99.2")
    assert p.weight_gb == 19.8
    assert p.runner == "llama-server-cuda"
    assert p.spill == "rpc:192.168.99.2"
    assert p.rpc_servers == ["192.168.99.2:50052"]
    assert 0 < p.ngl < 64  # some layers on-device, some spilled


def test_discovery_is_json_serialisable_smoke():
    # Must run (even GPU-less) and serialise without error.
    import json

    disco = discover()
    assert isinstance(disco.devices, list)
    assert isinstance(disco.riscv.detected, bool)
    _ = json.dumps(disco.to_dict(), default=str)
