"""Deterministic procedural video (animated GIF) generation."""

from __future__ import annotations

import hashlib
import math
import random
from pathlib import Path
from typing import List

from PIL import Image, ImageDraw


def generate_video(
    prompt: str,
    out: Path | str,
    *,
    seconds: float = 2.0,
    fps: int = 12,
    size: tuple[int, int] = (640, 640),
) -> Path:
    """Renders a looping abstract animation for *prompt* as a GIF."""
    seconds = max(0.2, float(seconds))
    fps = max(1, min(30, int(fps)))
    frame_count = max(2, int(round(seconds * fps)))
    digest = hashlib.sha256(prompt.encode("utf-8")).digest()
    rng = random.Random(int.from_bytes(digest[:8], "big"))

    width, height = size
    hue_a = [rng.randint(20, 90), rng.randint(30, 120), rng.randint(60, 160)]
    hue_b = [rng.randint(120, 255), rng.randint(60, 200), rng.randint(100, 255)]
    shapes = [
        (
            rng.random() * width,
            rng.random() * height,
            rng.randint(width // 12, width // 4),
            rng.uniform(-2.0, 2.0),
            rng.uniform(-2.0, 2.0),
            rng.randint(60, 160),
        )
        for _ in range(14)
    ]

    frames: List[Image.Image] = []
    for index in range(frame_count):
        phase = 2 * math.pi * index / frame_count
        canvas = Image.new("RGB", (width, height))
        draw = ImageDraw.Draw(canvas)
        for y in range(height):
            ratio = y / max(1, height - 1)
            color = tuple(
                int(hue_a[i] * (1 - ratio) + hue_b[i] * ratio * (0.75 + 0.25 * math.sin(phase + i)))
                for i in range(3)
            )
            draw.line([(0, y), (width, y)], fill=color)

        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        layer = ImageDraw.Draw(overlay)
        for cx, cy, radius, vx, vy, alpha in shapes:
            x = (cx + vx * 40 * math.sin(phase)) % width
            y = (cy + vy * 40 * math.cos(phase)) % height
            layer.ellipse([x - radius, y - radius, x + radius, y + radius], fill=(255, 255, 255, alpha // 3))
        frames.append(Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB"))

    out_path = Path(out).expanduser()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    duration_ms = int(1000 / fps)
    frames[0].save(
        out_path,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=duration_ms,
        loop=0,
        optimize=False,
    )
    return out_path
