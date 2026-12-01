"""loom gen: text, image, video, and code generation."""

from __future__ import annotations

import hashlib
import re
import subprocess
import sys
from pathlib import Path
from typing import Optional

import typer

from loom.gen.image import generate_image
from loom.gen.video import generate_video

gen_app = typer.Typer(add_completion=False, help="Generate text, images, video, or code locally.")


def _slug(prompt: str) -> str:
    words = re.findall(r"[a-z0-9]+", prompt.lower())[:4]
    digest = hashlib.sha1(prompt.encode("utf-8")).hexdigest()[:8]
    return "-".join(words) + "-" + digest if words else digest


@gen_app.command("image")
def image_cmd(
    prompt: str = typer.Argument(..., help="What to render."),
    out: Optional[Path] = typer.Option(None, "--out", "-o", help="Output PNG path."),
    size: int = typer.Option(1024, "--size", help="Square edge length in pixels."),
    seed: Optional[int] = typer.Option(None, "--seed", help="Override the deterministic seed."),
) -> None:
    """Render a deterministic PNG (procedural, not diffusion)."""
    target = out or Path("generated") / f"{_slug(prompt)}.png"
    path = generate_image(prompt, target, size=(size, size), seed=seed)
    typer.echo(str(path))


@gen_app.command("video")
def video_cmd(
    prompt: str = typer.Argument(..., help="What to animate."),
    out: Optional[Path] = typer.Option(None, "--out", "-o", help="Output GIF path."),
    seconds: float = typer.Option(2.0, "--seconds", help="Clip length in seconds."),
    fps: int = typer.Option(12, "--fps", help="Frames per second."),
) -> None:
    """Render a looping animated GIF (procedural, not a video model)."""
    target = out or Path("generated") / f"{_slug(prompt)}.gif"
    path = generate_video(prompt, target, seconds=seconds, fps=fps)
    typer.echo(str(path))


@gen_app.command("text")
def text_cmd(
    prompt: str = typer.Argument(..., help="Prompt for the local model."),
    model: str = typer.Option("qwen2.5:7b", "--model", "-m", help="Ollama model."),
    out: Optional[Path] = typer.Option(None, "--out", "-o", help="Optional output text file."),
) -> None:
    """Generate text with a local Ollama model."""
    from loom.harness.provider import OllamaProvider, ProviderError

    provider = OllamaProvider(model=model)
    try:
        message = provider.chat([{"role": "user", "content": prompt}])
    except ProviderError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from exc
    text = message.get("content", "")
    typer.echo(text)
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")


@gen_app.command("code")
def code_cmd(
    prompt: str = typer.Argument(..., help="Coding task for the Loom harness."),
    workspace: Path = typer.Option(Path("generated_code"), "--workspace", "-w", help="Target project directory."),
    model: str = typer.Option("qwen2.5:7b", "--model", "-m"),
) -> None:
    """Run the Loom coding harness in a target directory."""
    workspace.mkdir(parents=True, exist_ok=True)
    completed = subprocess.run(
        [sys.executable, "-m", "loom.harness.cli", "--workspace", str(workspace), "--model", model, "-p", prompt],
        check=False,
    )
    raise typer.Exit(code=completed.returncode)
