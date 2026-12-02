"""Local environment awareness for the Weft harness.

Read-only, bounded probes: GPU, RAM, git state, Ollama models, gateway and peer
reachability, and whether a training job is running. No telemetry, no writes,
and every probe has a short timeout so the harness stays responsive offline.
"""

from __future__ import annotations

import json
import os
import platform
import socket
import subprocess
import sys
import time
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

GATEWAY_URL = "http://127.0.0.1:8002"
OLLAMA_URL = "http://127.0.0.1:11434"
PEER_HOST = "192.168.99.2"


@dataclass
class GpuInfo:
    name: str
    total_mb: int
    used_mb: int
    free_mb: int
    utilization_pct: int
    temperature_c: int


@dataclass
class EnvironmentSnapshot:
    timestamp: str
    cwd: str
    os_name: str
    python: str
    git_root: Optional[str] = None
    git_branch: Optional[str] = None
    git_dirty: bool = False
    gpus: List[GpuInfo] = field(default_factory=list)
    cpu_cores: int = 0
    ram_total_mb: int = 0
    ram_available_mb: int = 0
    ollama_online: bool = False
    models: List[str] = field(default_factory=list)
    loaded_models: List[str] = field(default_factory=list)
    gateway_online: bool = False
    peer_online: bool = False
    training_active: bool = False
    suggested_model: Optional[str] = None
    notes: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["gpus"] = [asdict(gpu) for gpu in self.gpus]
        return data


def parse_nvidia_smi(text: str) -> List[GpuInfo]:
    gpus: List[GpuInfo] = []
    for line in text.splitlines():
        parts = [part.strip() for part in line.split(",")]
        if len(parts) < 5:
            continue
        try:
            total = int(float(parts[1]))
            used = int(float(parts[2]))
            utilization = int(float(parts[3]))
            temperature = int(float(parts[4])) if parts[4] else 0
        except ValueError:
            continue
        gpus.append(
            GpuInfo(
                name=parts[0],
                total_mb=total,
                used_mb=used,
                free_mb=max(0, total - used),
                utilization_pct=utilization,
                temperature_c=temperature,
            )
        )
    return gpus


def read_gpus() -> List[GpuInfo]:
    try:
        completed = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total,memory.used,utilization.gpu,temperature.gpu",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return []
    return parse_nvidia_smi(completed.stdout or "")


def _run(args: List[str], cwd: Path) -> Optional[str]:
    try:
        completed = subprocess.run(args, cwd=str(cwd), capture_output=True, text=True, timeout=3, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return completed.stdout.strip() if completed.returncode == 0 else None


def git_state(cwd: Path) -> Dict[str, Any]:
    root = _run(["git", "rev-parse", "--show-toplevel"], cwd)
    if not root:
        return {}
    branch = _run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd)
    status = _run(["git", "status", "--porcelain"], cwd)
    return {"git_root": root, "git_branch": branch, "git_dirty": bool(status)}


def _json_get(url: str, timeout: float = 0.8) -> Optional[Any]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except (OSError, ValueError, TimeoutError):
        return None


def _tcp(host: str, port: int, timeout: float = 0.35) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _training_active() -> bool:
    try:
        import psutil
    except ImportError:
        return False
    try:
        for process in psutil.process_iter(["cmdline"]):
            command = " ".join(process.info.get("cmdline") or [])
            if "train_lora.py" in command:
                return True
    except (psutil.Error, OSError):
        pass
    return False


def pick_model(models: List[str], free_vram_mb: int, loaded: List[str]) -> Optional[str]:
    if loaded:
        return loaded[0]
    if not models:
        return None
    small = [m for m in models if any(tag in m.lower() for tag in ("7b", "4b", "3b", "1.5b", "0.6b"))]
    coder = [m for m in small if "coder" in m.lower()]
    if free_vram_mb and free_vram_mb < 6000 and small:
        return (coder or small)[0]
    if free_vram_mb and free_vram_mb < 10000:
        return (coder or small or models)[0]
    return (coder or models)[0]


def snapshot(cwd: Optional[Path] = None) -> EnvironmentSnapshot:
    cwd = (cwd or Path.cwd()).resolve()
    snap = EnvironmentSnapshot(
        timestamp=datetime.now().strftime("%Y-%m-%d %H:%M"),
        cwd=str(cwd),
        os_name=f"{platform.system()} {platform.release()}",
        python=sys.version.split()[0],
        training_active=_training_active(),
    )
    snap.gpus = read_gpus()
    try:
        import psutil

        snap.cpu_cores = psutil.cpu_count(logical=True) or 0
        memory = psutil.virtual_memory()
        snap.ram_total_mb = int(memory.total / (1024 * 1024))
        snap.ram_available_mb = int(memory.available / (1024 * 1024))
    except ImportError:
        pass

    snap.__dict__.update(git_state(cwd))

    tags = _json_get(f"{OLLAMA_URL}/api/tags")
    if tags:
        snap.ollama_online = True
        snap.models = sorted(item.get("name", "") for item in tags.get("models", []) if item.get("name"))
    running = _json_get(f"{OLLAMA_URL}/api/ps")
    if running:
        snap.loaded_models = [
            item.get("name", "")
            for item in running.get("models", [])
            if item.get("name")
        ]

    snap.gateway_online = bool(_json_get(f"{GATEWAY_URL}/health"))
    snap.peer_online = _tcp(PEER_HOST, 11434)

    free_vram = min((gpu.free_mb for gpu in snap.gpus), default=0)
    snap.suggested_model = pick_model(snap.models, free_vram, snap.loaded_models)

    if not snap.gpus:
        snap.notes.append("no NVIDIA GPU detected; expect CPU-only speed")
    elif free_vram < 3000:
        snap.notes.append(f"VRAM is tight ({free_vram} MB free); prefer a 7B model")
    if snap.training_active:
        snap.notes.append("a QLoRA training job is running on this machine")
    if snap.loaded_models:
        snap.notes.append(f"already loaded: {', '.join(snap.loaded_models)}")
    if not snap.ollama_online:
        snap.notes.append("Ollama is not reachable on 127.0.0.1:11434")
    if snap.git_dirty:
        snap.notes.append("working tree has uncommitted changes")
    return snap


def render(snap: EnvironmentSnapshot) -> str:
    lines = [
        f"Weft environment · {snap.timestamp}",
        f"workspace  {snap.cwd}",
        f"os/python  {snap.os_name} · Python {snap.python}",
    ]
    if snap.git_root:
        state = "dirty" if snap.git_dirty else "clean"
        lines.append(f"git        {snap.git_branch} ({state}) · {snap.git_root}")
    if snap.gpus:
        for gpu in snap.gpus:
            lines.append(
                f"gpu        {gpu.name} · {gpu.used_mb}/{gpu.total_mb} MB used · "
                f"{gpu.utilization_pct}% · {gpu.temperature_c}C"
            )
    else:
        lines.append("gpu        none (CPU only)")
    lines.append(f"cpu/ram    {snap.cpu_cores} threads · {snap.ram_available_mb}/{snap.ram_total_mb} MB free")
    lines.append(
        f"ollama     {'online' if snap.ollama_online else 'offline'} · {len(snap.models)} models"
        + (f" · loaded {', '.join(snap.loaded_models)}" if snap.loaded_models else "")
    )
    lines.append(f"gateway    {'online' if snap.gateway_online else 'offline'} · peer {'online' if snap.peer_online else 'offline'}")
    if snap.suggested_model:
        lines.append(f"suggested  {snap.suggested_model}")
    for note in snap.notes:
        lines.append(f"note       {note}")
    return "\n".join(lines)
