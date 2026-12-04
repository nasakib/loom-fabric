"""Loom-specific tools for the coding harness.

These extend the six workspace primitives with capabilities that already exist
in ClothOS: local image/video generation, JIT kernels, and model/status probes.
They obey the same workspace jail and permission mode as the base tools.
"""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

from loom.harness.tools import ToolError, ToolResult, WorkspaceTools


def _slug(prompt: str) -> str:
    words = re.findall(r"[a-z0-9]+", prompt.lower())[:5]
    return "-".join(words) or "output"


def _json_get(url: str, timeout: float = 2.0) -> Optional[Any]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return None


def register_loom_tools(tools: WorkspaceTools) -> None:
    """Registers Loom generation, JIT, and telemetry tools on *tools*."""

    def loom_gen_image(prompt: str, path: Optional[str] = None, size: int = 768) -> ToolResult:
        if tools.permission == "read-only":
            raise ToolError("image generation writes files; workspace is read-only")
        from loom.gen.image import render_image

        size = max(64, min(2048, int(size)))
        target = tools.resolve(path or f"generated/{_slug(prompt)}-{int(time.time())}.png", for_write=True)
        result = render_image(prompt, target, size=(size, size))
        backend = result.get('provenance', 'procedural')
        detail = backend
        if backend == 'diffusion':
            detail = f"diffusion ({result.get('model')}, {result.get('steps')} steps, {result.get('elapsed_s')}s)"
        elif result.get('reason'):
            detail = f"procedural ({result['reason']})"
        return ToolResult(
            ok=True,
            output=f"image: {target} [{detail}]",
            meta={"path": str(target), "backend": backend, "image": result},
        )

    def loom_gen_video(
        prompt: str,
        path: Optional[str] = None,
        seconds: float = 2.0,
        fps: int = 12,
    ) -> ToolResult:
        if tools.permission == "read-only":
            raise ToolError("video generation writes files; workspace is read-only")
        from loom.gen.video import generate_video

        seconds = max(0.2, min(30.0, float(seconds)))
        fps = max(1, min(30, int(fps)))
        target = tools.resolve(path or f"generated/{_slug(prompt)}-{int(time.time())}.gif", for_write=True)
        generate_video(prompt, target, seconds=seconds, fps=fps)
        return ToolResult(ok=True, output=f"video: {target}", meta={"path": str(target)})

    def loom_jit(name: str, code: str, args: Optional[List[int]] = None) -> ToolResult:
        if tools.permission == "read-only":
            raise ToolError("JIT compilation executes code; workspace is read-only")
        try:
            from loom.clothos.ujit_engine import ClothOSJITKernelEngine
        except Exception as exc:  # noqa: BLE001 - optional native dependency
            raise ToolError(f"ujit is not available on this host: {exc}") from exc
        engine = ClothOSJITKernelEngine.get_instance()
        engine.compile_kernel(name, code)
        values = [int(v) for v in (args or [])]
        result = engine.dispatch(name, *values)
        return ToolResult(ok=True, output=f"{name}({', '.join(map(str, values))}) = {result}")

    def loom_models() -> ToolResult:
        payload = _json_get("http://127.0.0.1:11434/api/tags")
        if payload is None:
            raise ToolError("Ollama is not reachable at 127.0.0.1:11434")
        names = sorted(item.get("name", "") for item in payload.get("models", []) if item.get("name"))
        return ToolResult(ok=True, output="\n".join(names) or "[no models installed]")

    def loom_status() -> ToolResult:
        gateway = _json_get("http://127.0.0.1:8002/health")
        models = _json_get("http://127.0.0.1:11434/api/tags")
        lines = [
            f"workspace: {tools.root}",
            f"permission: {tools.permission}",
            f"gateway: {'ONLINE' if gateway else 'OFFLINE'} (127.0.0.1:8002)",
            f"ollama: {'ONLINE' if models else 'OFFLINE'} (127.0.0.1:11434)",
        ]
        if models:
            lines.append(f"models: {len(models.get('models', []))}")
        if gateway:
            lines.append(f"gateway service: {gateway.get('service', 'unknown')}")
        return ToolResult(ok=True, output="\n".join(lines))

    tools.register(
        "loom_gen_image",
        loom_gen_image,
        {
            "type": "function",
            "function": {
                "name": "loom_gen_image",
                "description": "Generate a deterministic PNG in the workspace from a prompt.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "prompt": {"type": "string"},
                        "path": {"type": "string", "description": "Optional workspace-relative output path."},
                        "size": {"type": "integer", "description": "Square edge in pixels (64-2048)."},
                    },
                    "required": ["prompt"],
                },
            },
        },
    )
    tools.register(
        "loom_gen_video",
        loom_gen_video,
        {
            "type": "function",
            "function": {
                "name": "loom_gen_video",
                "description": "Generate a looping GIF animation in the workspace from a prompt.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "prompt": {"type": "string"},
                        "path": {"type": "string"},
                        "seconds": {"type": "number", "description": "Clip length (0.2-30)."},
                        "fps": {"type": "integer", "description": "Frames per second (1-30)."},
                    },
                    "required": ["prompt"],
                },
            },
        },
    )
    tools.register(
        "loom_jit",
        loom_jit,
        {
            "type": "function",
            "function": {
                "name": "loom_jit",
                "description": "Compile ujit pseudocode to native machine code and call it with integer arguments.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "code": {"type": "string", "description": "ujit pseudocode, e.g. fn add(a: int, b: int) -> int { return a + b }"},
                        "args": {"type": "array", "items": {"type": "integer"}},
                    },
                    "required": ["name", "code"],
                },
            },
        },
    )
    tools.register(
        "loom_models",
        loom_models,
        {
            "type": "function",
            "function": {
                "name": "loom_models",
                "description": "List models installed in the local Ollama server.",
                "parameters": {"type": "object", "properties": {}},
            },
        },
    )
    def loom_env() -> ToolResult:
        from loom.harness.environment import render, snapshot

        return ToolResult(ok=True, output=render(snapshot(tools.root)))

    tools.register(
        "loom_env",
        loom_env,
        {
            "type": "function",
            "function": {
                "name": "loom_env",
                "description": "Report local GPU/RAM, git state, Ollama models, gateway, and peer status.",
                "parameters": {"type": "object", "properties": {}},
            },
        },
    )

    tools.register(
        "loom_status",
        loom_status,
        {
            "type": "function",
            "function": {
                "name": "loom_status",
                "description": "Report workspace, gateway, and Ollama status.",
                "parameters": {"type": "object", "properties": {}},
            },
        },
    )
