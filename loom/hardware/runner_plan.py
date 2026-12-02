"""Backend-validated model runner planning (`loom/hardware/runner_plan.py`).

Given a ``ClusterDiscovery`` (see ``loom.hardware.discovery``) and a model key, produce
a concrete runner strategy that uses only *validated* backends and measured usable
memory. It never emits the previously-broken "Vulkan dual-GPU tensor split" for cards
whose Vulkan heap cannot hold LLM tensors (e.g. RX 580/Polaris on Windows, or an
NVIDIA card under WDDM).

Run directly::

    python -m loom.hardware.runner_plan loom-sovereign
    python -m loom.hardware.runner_plan loom-sovereign-70b
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from loom.hardware.discovery import Backend, ClusterDiscovery, discover


# Approximate Q4_K_M weight footprints (GB). Matches loom.clothos.distributed.dual_gpu.
MODEL_WEIGHT_GB = {
    "70b": 43.0,
    "32b": 19.8,
    "sovereign": 19.8,
    "14b": 9.0,
    "deepseek": 9.0,
    "3b": 2.2,
    "7b": 4.8,
    "fast": 4.8,
    "coder": 4.8,
}

# Resolvable GGUF files staged under loom/clothos_root/models (CUDA / RPC runs).
GGUF_FILENAMES = {
    "70b": "loom-70b-q4.gguf",
    "sovereign": "loom-sovereign-32b.gguf",
    "coder": "qwen2.5-coder-7b-instruct-q4_k_m.gguf",
    "3b": "qwen2.5-3b-instruct-q4_k_m.gguf",
    "14b": "deepseek-r1-distill-qwen-7b-q4_k_m.gguf",
}

# Backend -> (binary dir, executable) under loom/clothos_root/bin.
BINARY_DIRS = {
    Backend.CUDA.value: "cuda",
    Backend.VULKAN.value: "",
}

# Ollama tags for local models that already exist in the local Ollama cache.
OLLAMA_TAGS = {
    "70b": "loom-70b:latest",
    "sovereign": "loom-sovereign:latest",
    "fast": "loom-sovereign-fast:latest",
    "coder": "qwen2.5-coder:7b",
    "14b": "deepseek-r1:14b",
    "3b": "qwen2.5:3b",
    "7b": "qwen2.5:7b",
}


# Layer counts used to compute how many layers fit on a validated device.
TOTAL_LAYERS = {
    "70b": 80,
    "sovereign": 64,
    "14b": 48,
    "fast": 28,
    "coder": 28,
    "3b": 24,
    "7b": 28,
}


def _bucket(model_key: str) -> str:
    k = model_key.lower().strip()
    # Order matters: 'loom-sovereign-fast' must hit 'fast' before 'sovereign',
    # and 'loom-sovereign-70b' must hit '70b' before 'sovereign'.
    if "70b" in k:
        return "70b"
    if "coder" in k:
        return "coder"
    if "fast" in k or "7b" in k or "drillbit" in k or "pilot" in k:
        return "fast"
    if "32b" in k or "sovereign" in k:
        return "sovereign"
    if "14b" in k or "deepseek" in k:
        return "14b"
    if "3b" in k:
        return "3b"
    return "7b"


@dataclass
class RunnerPlan:
    model_key: str
    bucket: str
    weight_gb: float
    runner: str                      # "ollama" | "llama-server-cuda"
    backend: str
    ollama_tag: Optional[str] = None
    gguf: Optional[str] = None
    primary_device: Optional[str] = None
    ngl: int = 0
    spill: str = "none"              # "none" | "local-cpu" | "rpc:<host>"
    rpc_servers: List[str] = field(default_factory=list)
    flags: List[str] = field(default_factory=list)
    reason: str = ""

    def to_dict(self):
        return {
            "model_key": self.model_key,
            "bucket": self.bucket,
            "weight_gb": self.weight_gb,
            "runner": self.runner,
            "backend": self.backend,
            "ollama_tag": self.ollama_tag,
            "gguf": self.gguf,
            "primary_device": self.primary_device,
            "ngl": self.ngl,
            "spill": self.spill,
            "rpc_servers": self.rpc_servers,
            "flags": self.flags,
            "reason": self.reason,
        }


def plan_model(
    model_key: str,
    disco: Optional[ClusterDiscovery] = None,
    head_ip: Optional[str] = None,
    rpc_port: int = 50052,
) -> RunnerPlan:
    """Plans the best validated runner for a model given discovered hardware."""
    disco = disco or discover()
    bucket = _bucket(model_key)
    weight_gb = MODEL_WEIGHT_GB.get(bucket, 4.8)

    best = disco.best_llm_device()
    if best is None:
        # No validated LLM device: everything spills to CPU.
        return RunnerPlan(
            model_key=model_key, bucket=bucket, weight_gb=weight_gb,
            runner="llama-server-cuda", backend=Backend.CPU.value,
            gguf=None, ngl=0, spill="local-cpu",
            reason="No validated LLM accelerator; CPU inference only.",
        )

    backend = best.validated_backends[0]
    usable_mb = best.usable_memory_mb.get(backend, 0)
    usable_gb = usable_mb / 1024.0

    # If a CUDA device can hold the whole model, Ollama's CUDA runner is the
    # proven, most-performant path on this hardware.
    if backend == Backend.CUDA.value and weight_gb <= usable_gb * 0.9:
        return RunnerPlan(
            model_key=model_key, bucket=bucket, weight_gb=weight_gb,
            runner="ollama", backend=Backend.CUDA.value,
            ollama_tag=OLLAMA_TAGS.get(bucket, "qwen2.5:7b"),
            primary_device=best.name, ngl=999, spill="none",
            reason=f"{weight_gb} GB fits in {best.name} CUDA ({usable_gb:.1f} GB usable).",
        )

    # Otherwise: model does not fully fit. Use the validated backend for as many
    # layers as fit, then spill the remainder to host RAM (or the head node over RPC).
    total_layers = TOTAL_LAYERS.get(bucket, 28)
    ngl = max(0, int((usable_gb / weight_gb) * total_layers))
    ngl = min(ngl, total_layers)

    rpc_servers = []
    spill = "local-cpu"
    if head_ip:
        rpc_servers.append(f"{head_ip}:{rpc_port}")
        spill = f"rpc:{head_ip}"

    runner = "llama-server-cuda" if backend == Backend.CUDA.value else "llama-server"

    return RunnerPlan(
        model_key=model_key, bucket=bucket, weight_gb=weight_gb,
        runner=runner, backend=backend,
        gguf=None,  # resolved by the caller from loom/clothos_root/models
        primary_device=best.name, ngl=ngl, spill=spill,
        rpc_servers=rpc_servers,
        flags=([] if not rpc_servers else [f"--rpc {','.join(rpc_servers)}"]),
        reason=(
            f"{weight_gb} GB exceeds {best.name} {backend} usable {usable_gb:.1f} GB; "
            f"{ngl}/{total_layers} layers on-device, remainder "
            f"{'spilling to head ' + str(rpc_servers) if head_ip else 'spilling to local host RAM'}."
        ),
    )


def launch_command(
    plan: RunnerPlan,
    models_dir: Optional[str] = None,
    bin_root: Optional[str] = None,
    port: int = 8080,
    ctx: int = 8192,
) -> Dict[str, Any]:
    """Turns a RunnerPlan into a concrete executable (argv + hints).

    Never shells out; returns a list of argv so callers can spawn without
    ``shell=True`` (matching the weft harness policy).
    """
    from pathlib import Path

    bin_root = Path(bin_root or Path(__file__).resolve().parents[3] / "loom" / "clothos_root" / "bin")
    models_dir = Path(models_dir or Path(__file__).resolve().parents[3] / "loom" / "clothos_root" / "models")

    if plan.runner == "ollama":
        return {
            "executable": "ollama",
            "args": ["run", plan.ollama_tag or "qwen2.5:7b"],
            "env": {"OLLAMA_KEEP_ALIVE": "5m"},
        }

    sub = BINARY_DIRS.get(plan.backend, "cuda")
    exe = bin_root / sub / "llama-server.exe"
    gguf = models_dir / GGUF_FILENAMES.get(plan.bucket, "loom-sovereign-32b.gguf")

    args = [str(exe), "--model", str(gguf), "--host", "127.0.0.1", "--port", str(port)]
    if plan.backend == Backend.CUDA.value:
        args += ["--device", "0"]
    args += ["-ngl", str(plan.ngl), "-c", str(ctx), "--flash-attn"]
    if plan.rpc_servers:
        args += ["--rpc", ",".join(plan.rpc_servers)]

    return {"executable": str(exe), "args": args, "env": {}}


def _render(p: RunnerPlan) -> str:
    return (
        f"model  : {p.model_key} ({p.bucket}, ~{p.weight_gb} GB)\n"
        f"runner : {p.runner} / {p.backend}\n"
        f"device : {p.primary_device} (ngl={p.ngl})\n"
        f"spill  : {p.spill}\n"
        f"tag    : {p.ollama_tag or '-'}\n"
        f"reason : {p.reason}"
    )


def main() -> int:
    model = sys.argv[1] if len(sys.argv) > 1 else "loom-sovereign"
    head_ip = sys.argv[2] if len(sys.argv) > 2 else "192.168.99.2"
    print(_render(plan_model(model, head_ip=head_ip)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
