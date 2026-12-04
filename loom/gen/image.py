"""Image generation: measured diffusion models when enabled, procedural otherwise."""

from __future__ import annotations

import hashlib
import random
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont


def _seed(prompt: str, seed: int | None) -> int:
    if seed is not None:
        return seed
    return int.from_bytes(hashlib.sha256(prompt.encode("utf-8")).digest()[:8], "big")


def _font(size: int):
    for name in ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _wrap(text: str, width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) <= width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines[:4]


def generate_image(
    prompt: str,
    out: Path | str,
    *,
    size: Tuple[int, int] = (1024, 1024),
    seed: int | None = None,
) -> Path:
    """Renders a deterministic abstract composition for *prompt* and saves a PNG."""
    rng = random.Random(_seed(prompt, seed))
    width, height = size
    canvas = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(canvas)

    base = (rng.randint(10, 60), rng.randint(10, 70), rng.randint(30, 90))
    accent = (rng.randint(120, 255), rng.randint(40, 200), rng.randint(80, 255))
    for y in range(height):
        ratio = y / max(1, height - 1)
        color = tuple(int(base[i] * (1 - ratio) + accent[i] * ratio * 0.65) for i in range(3))
        draw.line([(0, y), (width, y)], fill=color)

    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    layer = ImageDraw.Draw(overlay)
    for index in range(26):
        radius = rng.randint(width // 20, width // 3)
        cx = rng.randint(0, width)
        cy = rng.randint(0, height)
        color = (rng.randint(80, 255), rng.randint(80, 255), rng.randint(80, 255), rng.randint(24, 90))
        if index % 3 == 0:
            layer.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=color)
        else:
            points = [
                (cx + rng.randint(-radius, radius), cy + rng.randint(-radius, radius))
                for _ in range(3)
            ]
            layer.polygon(points, fill=color)
    canvas = Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")

    text_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    text_draw = ImageDraw.Draw(text_layer)
    font = _font(max(16, width // 32))
    lines = _wrap(prompt, 46)
    line_height = max(20, width // 26)
    block_height = line_height * len(lines)
    y = height - block_height - 48
    text_draw.rectangle([0, y - 16, width, height], fill=(0, 0, 0, 150))
    for line in lines:
        text_draw.text((40, y), line, font=font, fill=(255, 255, 255, 235))
        y += line_height

    final = Image.alpha_composite(canvas.convert("RGBA"), text_layer).convert("RGB")
    out_path = Path(out).expanduser()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    final.save(out_path, format="PNG")
    return out_path


def render_image(
    prompt: str,
    out: Path | str,
    *,
    size: Tuple[int, int] = (1024, 1024),
    seed: Optional[int] = None,
    backend: str = "auto",
    steps: Optional[int] = None,
    model: Optional[str] = None,
) -> Dict[str, Any]:
    """Renders an image and reports which backend actually produced it.

    ``backend`` is ``auto`` (diffusion when enabled and installed, procedural
    otherwise), ``procedural`` (never touches the model) or ``diffusion``
    (requires the model; raises ``DiffusionUnavailable`` instead of falling back).
    The returned dict always carries ``provenance`` so callers never present a
    procedural gradient as a model render.
    """
    if backend not in {"auto", "procedural", "diffusion"}:
        raise ValueError("backend must be auto, procedural or diffusion")
    fallback_reason = "procedural backend requested"
    if backend != "procedural":
        from loom.gen import diffusion

        state = diffusion.status()
        attempt = backend == "diffusion" or state["enabled"]
        if attempt:
            try:
                result = diffusion.generate_image(
                    prompt,
                    out,
                    size=size,
                    seed=seed,
                    steps=steps,
                    model=model,
                    force=(backend == "diffusion"),
                )
                return {**result, "requested_backend": backend}
            except diffusion.DiffusionUnavailable as exc:
                if backend == "diffusion":
                    raise
                fallback_reason = str(exc)
        else:
            fallback_reason = state["reason"] or "diffusion unavailable"

    path = generate_image(prompt, out, size=size, seed=seed)
    return {
        "png_file": str(path),
        "width": size[0],
        "height": size[1],
        "seed": _seed(prompt, seed),
        "provenance": "procedural",
        "reason": fallback_reason,
        "requested_backend": backend,
    }

