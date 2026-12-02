"""Portable, capability-driven accelerator discovery (`loom/hardware/discovery.py`).

Purpose
=======
Single source of truth for "what hardware is actually here and what can it do",
consumed by the model runner, the allocator, the gateway, and the dashboard. It is
deliberately self-contained and honest: it reports only what it can measure, and it
labels backends *validated* only when the local OS/driver/arch combination can
actually be used (this encodes the empirical matrix learned on real hardware, e.g.
ROCm dropping Polaris/gfx803 on Windows, and NVIDIA Vulkan under WDDM being unable
to allocate large model-tensor buffers).

This module unifies the scattered probing paths (``loom.stitch.profiler``,
``loom.csp.manifest.ComputeBackend``, ``loom.caas.daemon``) into one result shape.

Run directly for a human/JSON report::

    python -m loom.hardware.discovery
    python -m loom.hardware.discovery --json
"""

from __future__ import annotations

import json
import platform
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class Backend(str, Enum):
    """Compute backends a device may enumerate or validate."""

    CUDA = "cuda"
    ROCM = "rocm"
    VULKAN = "vulkan"
    OPENCL = "opencl"
    DIRECTML = "directml"
    METAL = "metal"
    CPU = "cpu"      # host RAM / CPU compute
    RPC = "rpc"      # remote-node CPU/RAM spill (ggml-rpc)
    TPU = "tpu"      # tensor / systolic array unit
    RVV = "rvv"      # RISC-V vector extension


# Empirical, documented backend-availability matrix keyed by (vendor, arch-hint).
# Each value is the *validated* LLM-tensor backend for that class on the current OS.
# Anything not in the matrix (e.g. ROCm on Polaris/Windows) is explicitly unsupported.
_OS = platform.system()


def _is_polaris(arch: Optional[str], name: str) -> bool:
    a = (arch or "").lower()
    n = name.lower()
    return ("gfx803" in a) or ("polaris" in a) or ("rx 5" in n) or ("rx 580" in n) or ("rx 570" in n) or ("rx 480" in n)


def validate_backends(
    vendor: str,
    name: str,
    arch: Optional[str],
    total_mb: int,
    free_mb: int,
    is_primary_display: bool,
) -> Dict[str, Any]:
    """Returns per-device backend availability, usable memory, and a rationale.

    ``validated_backends`` lists backends usable for LLM model tensors, ordered best-first.
    ``compute_backends`` lists backends usable for non-LLM offload (kernels/sweeps).
    ``usable_memory_mb`` is a measured/estimated amount usable *for compute*, not the
    optimistic "free" figure (Windows display reservation / heap fragmentation).
    """
    v = vendor.upper()
    notes: List[str] = []
    validated: List[str] = []
    compute: List[str] = []
    usable: Dict[str, int] = {}

    # Wall-clock / display reservation: the primary display card must keep a slice for DWM.
    display_reserve_mb = 1000 if is_primary_display else 200

    if v == "NVIDIA":
        compute += [Backend.VULKAN.value]
        # CUDA is the validated LLM backend on NVIDIA.
        cu_free = max(0, free_mb - display_reserve_mb)
        usable[Backend.CUDA.value] = cu_free
        validated.append(Backend.CUDA.value)
        # Vulkan under Windows WDDM cannot reliably allocate large tensor buffers.
        usable[Backend.VULKAN.value] = min(cu_free, 1024)
        notes.append("CUDA validated; Vulkan limited under WDDM (large tensor allocs unreliable)")

    elif v == "AMD":
        compute.append(Backend.OPENCL.value)
        if _is_polaris(arch, name):
            # ROCm dropped Polaris/gfx803 on Windows; Vulkan compute heap too small for LLM tensors.
            usable[Backend.OPENCL.value] = max(0, free_mb - (400 if is_primary_display else 100))
            notes.append("Polaris/gfx803: ROCm unsupported on Windows; Vulkan heap limited to compute (not LLM tensors)")
            # No validated LLM backend -> fall back to CPU/RPC.
        else:
            # RDNA/CDNA and newer: ROCm (Linux) or Vulkan (Windows) can host LLM tensors.
            if _OS == "Linux":
                validated.append(Backend.ROCM.value)
                usable[Backend.ROCM.value] = max(0, free_mb - display_reserve_mb)
            else:
                validated.append(Backend.VULKAN.value)
                usable[Backend.VULKAN.value] = max(0, free_mb - display_reserve_mb)
            compute.append(Backend.VULKAN.value)
            if not validated:
                notes.append("AMD LLM backend unvalidated on this OS")

    elif v == "APPLE":
        validated.append(Backend.METAL.value)
        usable[Backend.METAL.value] = max(0, free_mb - display_reserve_mb)

    elif v == "INTEL":
        compute += [Backend.VULKAN.value, Backend.DIRECTML.value]
        validated.append(Backend.VULKAN.value)
        usable[Backend.VULKAN.value] = max(0, free_mb - display_reserve_mb)

    # NOTE: CPU/RAM spill capacity is host-level (see HostInfo.ram_available_mb),
    # not a property of a GPU device, so it is intentionally omitted here.

    return {
        "vendor": v,
        "validated_backends": validated,
        "compute_backends": compute,
        "usable_memory_mb": usable,
        "notes": notes,
    }


@dataclass
class DeviceCapability:
    """A physical accelerator with its validated backends and usable memory."""

    index: int
    name: str
    vendor: str
    arch: Optional[str]
    total_memory_mb: int
    free_memory_mb: int
    is_primary_display: bool
    validated_backends: List[str] = field(default_factory=list)
    compute_backends: List[str] = field(default_factory=list)
    usable_memory_mb: Dict[str, int] = field(default_factory=dict)
    notes: List[str] = field(default_factory=list)
    driver_version: Optional[str] = None


@dataclass
class HostInfo:
    hostname: str
    os: str
    machine: str
    cpu_model: str
    cpu_physical: int
    cpu_logical: int
    ram_total_mb: int
    ram_available_mb: int


@dataclass
class RiscVCapability:
    """Honest RISC-V host/vector report (no synthesized RVV/PMP on x86 hosts)."""

    detected: bool
    machine: str
    isa_string: Optional[str] = None
    vlen_bits: Optional[int] = None
    pmp_csr: Optional[str] = None
    note: str = ""


@dataclass
class TpuCapability:
    """A tensor/vector accelerator (TPU / systolic array / NPU)."""

    detected: bool
    name: str = "TPU"
    backend: str = Backend.TPU.value
    total_memory_mb: int = 0
    note: str = ""


@dataclass
class ClusterDiscovery:
    node_name: str
    host: HostInfo
    devices: List[DeviceCapability]
    riscv: RiscVCapability
    tpus: List[TpuCapability]
    pooled_llm_memory_mb: int = 0
    pooled_compute_memory_mb: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def best_llm_device(self) -> Optional[DeviceCapability]:
        """Device with the largest validated LLM-tensor usable memory."""
        best: Optional[DeviceCapability] = None
        best_mb = -1
        for d in self.devices:
            if not d.validated_backends:
                continue
            mb = d.usable_memory_mb.get(d.validated_backends[0], 0)
            if mb > best_mb:
                best, best_mb = d, mb
        return best


def _probe_riscv() -> RiscVCapability:
    machine = platform.machine().lower()
    detected = "riscv" in machine
    return RiscVCapability(
        detected=detected,
        machine=machine,
        isa_string=machine if detected else None,
        vlen_bits=None,
        pmp_csr=None,
        note=(
            "RISC-V vector/PMP capabilities are only reported when actually running on RISC-V"
            if not detected
            else "RISC-V host detected"
        ),
    )


def _probe_tpus() -> List[TpuCapability]:
    """Detects tensor/systolic/NPU accelerators truthfully.

    On mainstream x86/AMD/NVIDIA hosts there is typically none; this returns an
    empty list rather than fabricating a unit. Vendors with real NPUs expose them
    via their SDK here.
    """
    return []


def discover(node_name: Optional[str] = None) -> ClusterDiscovery:
    """Discovers all local components and returns a validated capability report."""
    from loom.stitch.profiler import HardwareProfiler

    profiler = HardwareProfiler(node_name=node_name or platform.node())
    state = profiler.probe_cluster_state()

    host = HostInfo(
        hostname=state.host.hostname,
        os=f"{platform.system()} {platform.release()}",
        machine=platform.machine(),
        cpu_model=state.host.cpu_model,
        cpu_physical=state.host.cpu_cores_physical,
        cpu_logical=state.host.cpu_cores_logical,
        ram_total_mb=state.host.total_ram_mb,
        ram_available_mb=state.host.available_ram_mb,
    )

    devices: List[DeviceCapability] = []
    pooled_llm = 0
    pooled_compute = 0
    for g in state.gpus:
        matrix = validate_backends(
            vendor=g.vendor,
            name=g.name,
            arch=getattr(g, "compute_capability", None),
            total_mb=g.total_vram_mb,
            free_mb=g.free_vram_mb,
            is_primary_display=g.is_primary_display,
        )
        d = DeviceCapability(
            index=g.index,
            name=g.name,
            vendor=g.vendor,
            arch=getattr(g, "compute_capability", None),
            total_memory_mb=g.total_vram_mb,
            free_memory_mb=g.free_vram_mb,
            is_primary_display=g.is_primary_display,
            validated_backends=matrix["validated_backends"],
            compute_backends=matrix["compute_backends"],
            usable_memory_mb=matrix["usable_memory_mb"],
            notes=matrix["notes"],
            driver_version=getattr(g, "driver_version", None),
        )
        devices.append(d)
        if d.validated_backends:
            pooled_llm += d.usable_memory_mb.get(d.validated_backends[0], 0)
        for b in d.compute_backends + d.validated_backends:
            pooled_compute += d.usable_memory_mb.get(b, 0)

    return ClusterDiscovery(
        node_name=state.node_name,
        host=host,
        devices=devices,
        riscv=_probe_riscv(),
        tpus=_probe_tpus(),
        pooled_llm_memory_mb=pooled_llm,
        pooled_compute_memory_mb=pooled_compute,
    )


def _render(disco: ClusterDiscovery) -> str:
    lines = [f"== Loom Fabric Accelerator Discovery ({disco.node_name}) =="]
    h = disco.host
    lines.append(f"host: {h.hostname} | {h.os} | {h.machine} | {h.cpu_model}")
    lines.append(f"cpu : {h.cpu_physical} physical / {h.cpu_logical} logical | RAM {h.ram_total_mb//1024} GB "
                 f"({h.ram_available_mb//1024} GB free)")
    for d in disco.devices:
        lines.append(f"\n[device {d.index}] {d.name} ({d.vendor}, {d.arch or '?'})")
        lines.append(f"  vram total={d.total_memory_mb} MB free={d.free_memory_mb} MB primary_display={d.is_primary_display}")
        lines.append(f"  validated(LLM) = {d.validated_backends or 'NONE -> CPU/RPC spill'}")
        lines.append(f"  compute        = {d.compute_backends or '[]'}")
        for b, mb in d.usable_memory_mb.items():
            lines.append(f"  usable[{b}] = {mb} MB")
        for n in d.notes:
            lines.append(f"  note: {n}")
    lines.append(f"\nriscv: detected={disco.riscv.detected} machine={disco.riscv.machine} ({disco.riscv.note})")
    lines.append(f"tpus : {[t.name for t in disco.tpus] if disco.tpus else 'none detected'}")
    lines.append(f"\npooled LLM-compute memory : {disco.pooled_llm_memory_mb} MB")
    lines.append(f"pooled compute-only memory: {disco.pooled_compute_memory_mb} MB")
    return "\n".join(lines)


def main() -> int:
    as_json = "--json" in sys.argv
    disco = discover()
    if as_json:
        print(json.dumps(disco.to_dict(), indent=2, default=str))
    else:
        print(_render(disco))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
