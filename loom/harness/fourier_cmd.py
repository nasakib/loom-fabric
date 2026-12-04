"""Headless Fourier CAD instruments: measured spectrum -> STL/STEP (`loom/harness/fourier_cmd.py`).

The commands record real samples (CPU load, a NumPy compute burst, request latency)
and draft the same watertight spectral solid the dashboard shows, so scripting and
CI can snapshot computation geometry without a browser.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer

app = typer.Typer(help="Fourier CAD instruments over the measured computation spectrum.")


def _store():
    from loom.visualization.fourier import InstrumentStore

    return InstrumentStore()


def _observe(harmonics: int):
    from loom.visualization.fourier import measured_observation

    return measured_observation(harmonics)


@app.command("status")
def status(
    harmonics: int = typer.Option(10, "--harmonics", help="Number of modes to report."),
    as_json: bool = typer.Option(False, "--json", help="Emit JSON."),
) -> None:
    """Record one measured sample and print its spectrum."""
    analysis = _observe(harmonics)
    if not analysis.get('ready'):
        typer.echo(f"collecting measured samples ({analysis.get('sample_count', 0)}/{analysis.get('required_samples', 4)})")
        return
    if as_json:
        typer.echo(json.dumps(analysis, indent=2))
        return
    inst = analysis.get('instrumentation') or {}
    typer.echo(f"samples {analysis['sample_count']} · dominant mode {analysis['dominant_mode']} · energy {analysis['spectral_energy']:.4f}")
    typer.echo(f"cpu {inst.get('cpu_percent', 0):.1f}% · burst {inst.get('numpy_burst_ms', 0):.3f} ms · latency {inst.get('mean_request_latency_ms', 0):.3f} ms")


@app.command("export")
def export(
    out: Path = typer.Option(Path("fourier_spectral"), "--out", "-o", help="Output path stem (writes .stl and .step)."),
    harmonics: int = typer.Option(10, "--harmonics", help="Number of modes in the solid."),
    resolution: int = typer.Option(14, "--resolution", help="Radial and angular tessellation."),
) -> None:
    """Write the current measured spectrum as STL and AP214 STEP."""
    from loom.clothos.art.cad_kernel import generate_fourier_mesh, write_binary_stl, write_step_ap214

    analysis = _observe(harmonics)
    if not analysis.get('ready'):
        typer.echo("error: not enough measured samples yet; retry in a moment", err=True)
        raise typer.Exit(code=1)
    mesh = generate_fourier_mesh(
        analysis['harmonics'],
        rings=min(48, max(8, resolution * 2)),
        segments=min(96, max(16, resolution * 4)),
    )
    stl_path = out.with_suffix('.stl')
    step_path = out.with_suffix('.step')
    stl_path.parent.mkdir(parents=True, exist_ok=True)
    write_binary_stl(stl_path, mesh)
    write_step_ap214(step_path, mesh, title=mesh.get('title'))
    typer.echo(f"wrote {stl_path} ({mesh['triangle_count']} triangles) and {step_path}")


@app.command("save")
def save(
    name: str = typer.Argument(..., help="Instrument name."),
    harmonics: int = typer.Option(10, "--harmonics", help="Number of modes to capture."),
) -> None:
    """Capture the current measured spectrum under a name."""
    analysis = _observe(harmonics)
    if not analysis.get('ready'):
        typer.echo("error: not enough measured samples yet", err=True)
        raise typer.Exit(code=1)
    try:
        record = _store().save(name, analysis['harmonics'], analysis.get('instrumentation'))
    except ValueError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=1) from exc
    typer.echo(f"saved instrument {record['name']} at {record['captured_at']} ({len(record['harmonics'])} modes)")


@app.command("list")
def list_instruments(
    as_json: bool = typer.Option(False, "--json", help="Emit JSON."),
) -> None:
    """List saved instruments."""
    rows = _store().list()
    if as_json:
        typer.echo(json.dumps(rows, indent=2))
        return
    if not rows:
        typer.echo("no saved instruments")
        return
    for row in rows:
        typer.echo(f"{row['name']:<24} {row['captured_at']}  {row['harmonics']} modes")


@app.command("drift")
def drift(
    name: str = typer.Argument(..., help="Saved instrument to compare against."),
    harmonics: int = typer.Option(10, "--harmonics", help="Number of modes to compare."),
    as_json: bool = typer.Option(False, "--json", help="Emit JSON."),
) -> None:
    """Compare the current measured spectrum against a saved instrument."""
    analysis = _observe(harmonics)
    if not analysis.get('ready'):
        typer.echo("error: not enough measured samples yet", err=True)
        raise typer.Exit(code=1)
    try:
        result = _store().drift(name, analysis['harmonics'])
    except (KeyError, ValueError) as exc:
        typer.echo(f"error: unknown or invalid instrument {name!r} ({exc})", err=True)
        raise typer.Exit(code=1) from exc
    if as_json:
        typer.echo(json.dumps(result, indent=2))
        return
    typer.echo(f"drift {result['total_drift']:.4f} · dominant {result['dominant_mode_baseline']} -> {result['dominant_mode_current']}" + (" (shifted)" if result["dominant_shifted"] else ""))


@app.command("delete")
def delete(
    name: str = typer.Argument(..., help="Instrument to remove."),
) -> None:
    """Remove a saved instrument."""
    try:
        removed = _store().delete(name)
    except ValueError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=1) from exc
    if not removed:
        typer.echo(f"error: unknown instrument {name!r}", err=True)
        raise typer.Exit(code=1)
    typer.echo(f"deleted {name}")
