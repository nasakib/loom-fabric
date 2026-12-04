"""loom gen: text, image, video, and code generation."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Optional

import typer

from loom.gen.image import generate_image, render_image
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
    seed: Optional[int] = typer.Option(None, "--seed", help="Override the seed."),
    backend: str = typer.Option("auto", "--backend", help="auto | procedural | diffusion."),
    steps: Optional[int] = typer.Option(None, "--steps", help="Diffusion steps (model default when unset)."),
    model: Optional[str] = typer.Option(None, "--model", "-m", help="HuggingFace model id."),
) -> None:
    """Render a PNG with the diffusion model when enabled, else procedurally."""
    target = out or Path("generated") / f"{_slug(prompt)}.png"
    try:
        result = render_image(
            prompt, target, size=(size, size), seed=seed, backend=backend, steps=steps, model=model
        )
    except (ValueError, RuntimeError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=1) from exc
    typer.echo(result["png_file"])
    if result["provenance"] == "diffusion":
        typer.echo(
            f"backend: diffusion · {result['model']} · {result['device']} {result['dtype']} · "
            f"{result['steps']} steps · {result['elapsed_s']}s",
            err=True,
        )
    else:
        typer.echo(f"backend: procedural ({result.get('reason', '')})", err=True)


@gen_app.command("backend")
def backend_cmd(
    as_json: bool = typer.Option(False, "--json", help="Emit JSON."),
) -> None:
    """Report diffusion availability, model cache and device."""
    from loom.gen import diffusion

    state = diffusion.status()
    if as_json:
        typer.echo(json.dumps(state, indent=2))
        return
    typer.echo(f"gate        {state['gate']}")
    typer.echo(f"model       {state['model']}")
    typer.echo(f"cached      {state['cached']} ({state['cache_path']})")
    typer.echo(f"packages    " + (", ".join(state["missing_packages"]) + " missing" if state["missing_packages"] else "all present"))
    typer.echo(f"enabled     {state['enabled']}")
    typer.echo(f"device      {state['device']} · dtype {state['dtype']} · {state['steps']} steps")
    if state["reason"]:
        typer.echo(f"note        {state['reason']}")


@gen_app.command("fetch")
def fetch_cmd(
    model: Optional[str] = typer.Option(None, "--model", "-m", help="HuggingFace model id."),
) -> None:
    """Download (or verify) the diffusion model in the HuggingFace cache."""
    from loom.gen import diffusion

    try:
        info = diffusion.fetch_model(model)
    except (diffusion.DiffusionUnavailable, ValueError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=1) from exc
    typer.echo(f"{info['model']} -> {info['path']} ({info['files']} files, {info['bytes'] / 1e9:.2f} GB, {info['elapsed_s']}s)")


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
