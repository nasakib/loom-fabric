"""HuggingFace diffusion backend for local image synthesis.

The backend is optional and inert unless enabled. It imports torch and diffusers
lazily, loads a Stable Diffusion pipeline from the HuggingFace hub (or the local
hub cache when offline), and returns the provenance of every image it writes so
callers can never mistake a model render for a procedural one.

Enablement:

    LOOM_DIFFUSION=1       always use the model when installed
    LOOM_DIFFUSION=auto    use the model only when installed and already cached
    unset / 0              never use the model (procedural path)

Model and runtime knobs:

    LOOM_DIFFUSION_MODEL     default segmind/tiny-sd
    LOOM_DIFFUSION_DEVICE    auto | cuda | mps | cpu
    LOOM_DIFFUSION_DTYPE     auto | float16 | bfloat16 | float32
    LOOM_DIFFUSION_STEPS     default 8
    LOOM_DIFFUSION_GUIDANCE  default 7.5
    LOOM_DIFFUSION_OFFLINE   1 to forbid hub downloads
    LOOM_DIFFUSION_THREADS   optional torch CPU thread count

Install the runtime with `pip install -e ".[diffusion]"`. A CUDA build of torch
is strongly recommended; the CPU build works but is slow.
"""

from __future__ import annotations

import importlib.util
import os
import re
import threading
import time
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

DEFAULT_MODEL = "segmind/tiny-sd"
PACKAGES = ("torch", "diffusers", "transformers", "accelerate", "safetensors", "huggingface_hub")

_MODEL_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}/[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_TRUE = {"1", "true", "yes", "on"}
_FALSE = {"", "0", "false", "no", "off"}

_PIPELINE_LOCK = threading.Lock()
_PIPELINE_CACHE: Dict[Tuple[str, str, str, bool], Any] = {}


class DiffusionUnavailable(RuntimeError):
    """Raised when the diffusion backend cannot serve a request."""


def validate_model_id(model_id: str) -> str:
    """Accepts owner/name ids only; rejects paths, URLs and empty values."""
    clean = (model_id or "").strip()
    if not _MODEL_ID.match(clean):
        raise ValueError("model id must look like owner/name (letters, digits, dot, dash, underscore)")
    return clean


def _gate() -> str:
    raw = os.environ.get("LOOM_DIFFUSION", "").strip().lower()
    if raw == "auto":
        return "auto"
    if raw in _TRUE:
        return "on"
    return "off"


def missing_packages() -> list[str]:
    """Returns the runtime packages that are not importable."""
    return [name for name in PACKAGES if importlib.util.find_spec(name) is None]


def hf_cache_dir() -> Path:
    """Resolves the HuggingFace hub cache without importing huggingface_hub."""
    explicit = os.environ.get("HUGGINGFACE_HUB_CACHE") or os.environ.get("HF_HUB_CACHE")
    if explicit:
        return Path(explicit).expanduser()
    hf_home = os.environ.get("HF_HOME")
    if hf_home:
        return Path(hf_home).expanduser() / "hub"
    xdg = os.environ.get("XDG_CACHE_HOME")
    if xdg:
        return Path(xdg).expanduser() / "huggingface" / "hub"
    return Path.home() / ".cache" / "huggingface" / "hub"


def model_cache_dir(model_id: str, cache_dir: Optional[Path] = None) -> Path:
    """Returns the on-disk cache directory for owner/name."""
    owner, name = validate_model_id(model_id).split('/', 1)
    root = Path(cache_dir).expanduser() if cache_dir else hf_cache_dir()
    return root / f"models--{owner}--{name}"


def is_cached(model_id: str, cache_dir: Optional[Path] = None) -> bool:
    """True when the hub cache holds a real snapshot (not just an empty directory)."""
    root = model_cache_dir(model_id, cache_dir)
    if not root.exists():
        return False
    snapshots = root / "snapshots"
    if not snapshots.exists():
        return False
    for candidate in snapshots.iterdir():
        if candidate.is_dir() and any(candidate.iterdir()):
            return True
    return False


def _device(requested: Optional[str] = None) -> str:
    wanted = (requested or os.environ.get("LOOM_DIFFUSION_DEVICE", "auto")).strip().lower()
    if wanted != "auto":
        if wanted not in {"cpu", "cuda", "mps"}:
            raise ValueError("device must be auto, cpu, cuda or mps")
        return wanted
    try:
        import torch
    except Exception:
        return "cpu"
    if torch.cuda.is_available():
        return "cuda"
    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def _dtype_name(device: str, requested: Optional[str] = None) -> str:
    wanted = (requested or os.environ.get("LOOM_DIFFUSION_DTYPE", "auto")).strip().lower()
    if wanted != "auto":
        if wanted not in {"float16", "bfloat16", "float32"}:
            raise ValueError("dtype must be auto, float16, bfloat16 or float32")
        return wanted
    return "float32" if device == "cpu" else "float16"


def _torch():
    """Imports torch lazily; isolated so tests can stub the runtime."""
    import torch

    return torch


def _torch_dtype(name: str):
    torch = _torch()

    return {
        "float16": torch.float16,
        "bfloat16": torch.bfloat16,
        "float32": torch.float32,
    }[name]


def settings() -> Dict[str, Any]:
    """Returns the effective environment configuration (no imports, no I/O)."""
    steps = max(1, min(100, int(os.environ.get("LOOM_DIFFUSION_STEPS", "8"))))
    guidance = max(0.0, min(20.0, float(os.environ.get("LOOM_DIFFUSION_GUIDANCE", "7.5"))))
    offline = os.environ.get("LOOM_DIFFUSION_OFFLINE", "").strip().lower() in _TRUE
    return {
        "gate": _gate(),
        "model": validate_model_id(os.environ.get("LOOM_DIFFUSION_MODEL", DEFAULT_MODEL)),
        "device": os.environ.get("LOOM_DIFFUSION_DEVICE", "auto").strip().lower() or "auto",
        "dtype": os.environ.get("LOOM_DIFFUSION_DTYPE", "auto").strip().lower() or "auto",
        "steps": steps,
        "guidance": guidance,
        "offline": offline,
        "cache_dir": str(hf_cache_dir()),
    }


def status() -> Dict[str, Any]:
    """Reports whether diffusion can serve a request right now, and why not."""
    config = settings()
    missing = missing_packages()
    cached = is_cached(config["model"])
    gate = config["gate"]
    enabled = gate == "on" or (gate == "auto" and not missing and cached)
    reason = ""
    if gate == "off":
        reason = "disabled: set LOOM_DIFFUSION=1 or =auto to enable"
    elif missing:
        reason = "missing packages: " + ", ".join(missing) + " (pip install -e \".[diffusion]\")"
    elif not cached and config["offline"]:
        reason = f"model {config['model']} is not in the hub cache and LOOM_DIFFUSION_OFFLINE=1"
    elif gate == "auto" and not cached:
        reason = f"model {config['model']} is not cached; run `loom gen fetch` or set LOOM_DIFFUSION=1"
    return {
        **config,
        "packages": {name: name not in missing for name in PACKAGES},
        "missing_packages": missing,
        "cached": cached,
        "cache_path": str(model_cache_dir(config["model"])),
        "enabled": enabled,
        "usable": enabled and not missing and (cached or not config["offline"]),
        "reason": reason,
        "provenance": "diffusion",
    }


def _load_pipeline(
    model_id: str,
    *,
    device: str,
    dtype: str,
    cache_dir: Optional[Path],
    offline: bool,
):
    """Loads and caches a StableDiffusionPipeline (isolated for tests)."""
    key = (model_id, device, dtype, offline)
    with _PIPELINE_LOCK:
        cached = _PIPELINE_CACHE.get(key)
        if cached is not None:
            return cached
        import torch
        from diffusers import StableDiffusionPipeline

        torch_dtype = _torch_dtype(dtype)
        pipe = StableDiffusionPipeline.from_pretrained(
            model_id,
            torch_dtype=torch_dtype,
            cache_dir=str(cache_dir) if cache_dir else None,
            local_files_only=bool(offline),
            safety_checker=None,
            requires_safety_checker=False,
        )
        pipe.set_progress_bar_config(disable=True)
        pipe.to(device)
        if device == "cuda":
            pipe.enable_attention_slicing()
        _PIPELINE_CACHE[key] = pipe
        return pipe


def clear_pipeline_cache() -> None:
    """Drops loaded pipelines (tests and long-running sessions)."""
    with _PIPELINE_LOCK:
        _PIPELINE_CACHE.clear()


def _clamp_pixels(value: int) -> int:
    return max(256, min(1024, int(value) // 8 * 8))


def generate_image(
    prompt: str,
    out: Path | str,
    *,
    size: Tuple[int, int] = (512, 512),
    seed: Optional[int] = None,
    steps: Optional[int] = None,
    guidance: Optional[float] = None,
    model: Optional[str] = None,
    device: Optional[str] = None,
    cache_dir: Optional[Path | str] = None,
    offline: Optional[bool] = None,
    force: bool = False,
) -> Dict[str, Any]:
    """Generates one PNG with the diffusion model and returns its provenance."""
    text = (prompt or "").strip()
    if not text:
        raise ValueError("prompt must not be empty")
    config = settings()
    model_id = validate_model_id(model or config["model"])
    missing = missing_packages()
    if missing:
        raise DiffusionUnavailable(
            "diffusion runtime missing: "
            + ", ".join(missing)
            + " (install with: pip install -e \".[diffusion]\")"
        )
    if not force and config["gate"] == "off":
        raise DiffusionUnavailable("diffusion is disabled: set LOOM_DIFFUSION=1 or =auto, or pass backend='diffusion'")
    use_offline = bool(config["offline"] if offline is None else offline)
    cache = Path(cache_dir).expanduser() if cache_dir else Path(config["cache_dir"])
    if use_offline and not is_cached(model_id, cache):
        raise DiffusionUnavailable(f"model {model_id} is not cached and offline mode is on")

    target_device = _device(device)
    dtype = _dtype_name(target_device, config["dtype"] if device is None or config["device"] == "auto" else None)
    width = _clamp_pixels(size[0])
    height = _clamp_pixels(size[1])
    step_count = max(1, min(100, int(steps if steps is not None else config["steps"])))
    guidance_scale = max(0.0, min(20.0, float(guidance if guidance is not None else config["guidance"])))

    started = time.perf_counter()
    try:
        pipe = _load_pipeline(model_id, device=target_device, dtype=dtype, cache_dir=cache, offline=use_offline)
        torch = _torch()
        threads = os.environ.get("LOOM_DIFFUSION_THREADS", "").strip()
        if threads.isdigit() and target_device == 'cpu':
            torch.set_num_threads(max(1, min(64, int(threads))))

        generator = torch.Generator(device=target_device)
        actual_seed = int(seed) if seed is not None else int.from_bytes(os.urandom(4), "big")
        generator.manual_seed(actual_seed)
        result = pipe(
            prompt=text,
            num_inference_steps=step_count,
            guidance_scale=guidance_scale,
            width=width,
            height=height,
            generator=generator,
        )
        image = result.images[0]
    except DiffusionUnavailable:
        raise
    except Exception as exc:
        raise DiffusionUnavailable(f"diffusion pipeline failed: {type(exc).__name__}: {exc}") from exc

    out_path = Path(out).expanduser()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(out_path, format="PNG")
    return {
        "png_file": str(out_path),
        "width": width,
        "height": height,
        "seed": actual_seed,
        "steps": step_count,
        "guidance": guidance_scale,
        "model": model_id,
        "device": target_device,
        "dtype": dtype,
        "elapsed_s": round(time.perf_counter() - started, 3),
        "pipeline_class": type(pipe).__name__,
        "provenance": "diffusion",
    }


def fetch_model(
    model: Optional[str] = None,
    *,
    cache_dir: Optional[Path | str] = None,
    revision: Optional[str] = None,
) -> Dict[str, Any]:
    """Downloads (or verifies) the model snapshot in the HuggingFace hub cache."""
    config = settings()
    model_id = validate_model_id(model or config["model"])
    if importlib.util.find_spec("huggingface_hub") is None:
        raise DiffusionUnavailable("huggingface_hub is not installed")
    from huggingface_hub import snapshot_download

    started = time.perf_counter()
    path = snapshot_download(
        model_id,
        revision=revision,
        cache_dir=str(cache_dir) if cache_dir else None,
    )
    root = Path(path)
    files = [p for p in root.rglob("*") if p.is_file()]
    return {
        "model": model_id,
        "path": str(root),
        "files": len(files),
        "bytes": sum(p.stat().st_size for p in files),
        "elapsed_s": round(time.perf_counter() - started, 3),
        "cached": is_cached(model_id, Path(cache_dir) if cache_dir else None),
    }
