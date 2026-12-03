"""Measured-signal visualisation primitives for the ClothOS STEM CAD engine.

Only measured computation telemetry is analysed here; nothing in this package
fabricates machine load or model output.
"""

from __future__ import annotations

__all__ = [
    "ComputationSignal",
    "computation_signal",
    "dft",
    "measure_microbenchmark",
    "reconstruction",
    "waveform",
    "spectral_profile",
    "MIN_SAMPLES",
]

from loom.visualization.fourier import (
    MIN_SAMPLES,
    ComputationSignal,
    computation_signal,
    dft,
    measure_microbenchmark,
    reconstruction,
    spectral_profile,
    waveform,
)
