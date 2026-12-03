"""Measured signal acquisition and Fourier analysis for live computation visuals.

This module contains no simulation of machine load. A caller supplies samples
from a real computation (request latency, a measured micro-benchmark, CPU load);
the Fourier coefficients, energy and dominant modes are computed from those
samples with NumPy's real DFT. A rectangular window is used so integer-cycle
content reconstructs exactly; non-integer cycles show ordinary leakage.

Sampling is indexed rather than timestamped: the viewer polls at a steady
cadence, so each sample is one poll interval. Reported frequencies are cycles
per sample, not hertz.
"""

from __future__ import annotations

import math
import time
from collections import deque
from typing import Deque, Dict, List, Optional, Sequence

import numpy as np

MIN_SAMPLES = 4


def dft(values: Sequence[float], harmonics: int = 12) -> Dict[str, object]:
    """Returns real Fourier coefficients and spectral energy for a sample series."""
    samples = np.asarray(values, dtype=float)
    if samples.ndim != 1 or len(samples) < MIN_SAMPLES:
        raise ValueError(f"at least {MIN_SAMPLES} one-dimensional samples are required")
    if not np.all(np.isfinite(samples)):
        raise ValueError("signal samples must be finite")
    centered = samples - samples.mean()
    count = min(max(1, int(harmonics)), (len(samples) - 1) // 2)
    spectrum = np.fft.rfft(centered)
    frequencies = np.fft.rfftfreq(len(centered), d=1.0)
    amplitudes = 2.0 * np.abs(spectrum) / len(centered)
    result: List[Dict[str, float]] = []
    total_energy = float(np.sum(amplitudes[1:] ** 2) / 2.0)
    for index in range(1, count + 1):
        real = float(spectrum[index].real)
        imag = float(spectrum[index].imag)
        result.append(
            {
                "mode": index,
                "frequency": float(frequencies[index]),
                "real": real,
                "imag": imag,
                "amplitude": float(amplitudes[index]),
                "phase": float(math.atan2(imag, real)),
                "energy_fraction": float((amplitudes[index] ** 2 / 2.0) / total_energy) if total_energy else 0.0,
            }
        )
    dominant = max(result, key=lambda row: row["amplitude"]) if result else None
    return {
        "sample_count": int(len(samples)),
        "mean": float(samples.mean()),
        "rms": float(np.sqrt(np.mean(centered**2))),
        "peak": float(np.max(np.abs(centered))),
        "harmonics": result,
        "dominant_mode": dominant["mode"] if dominant else 0,
        "dominant_frequency": dominant["frequency"] if dominant else 0.0,
        "spectral_energy": total_energy,
        "source": "measured",
    }


def reconstruction(coefficients: Sequence[Dict[str, float]], x: float) -> float:
    """Evaluates the Fourier series at normalized x in [0, 1] (one full record)."""
    return float(
        sum(
            float(row["amplitude"])
            * math.cos(2.0 * math.pi * float(row["mode"]) * x + float(row["phase"]))
            for row in coefficients
        )
    )


def waveform(coefficients: Sequence[Dict[str, float]], points: int = 96) -> List[float]:
    """Samples the reconstructed series over one normalized period."""
    count = max(8, int(points))
    return [round(reconstruction(coefficients, i / (count - 1)), 6) for i in range(count)]


def spectral_profile(coefficients: Sequence[Dict[str, float]], theta: float) -> float:
    """Sums amplitude-normalized harmonics at an angle, in [-1, 1]."""
    if not coefficients:
        return 0.0
    peak = max(abs(float(row["amplitude"])) for row in coefficients) or 1.0
    weights = [abs(float(row['amplitude'])) / peak for row in coefficients]
    total = sum(weights) or 1.0
    value = sum(
        weight * math.cos(float(row['mode']) * theta + float(row['phase']))
        for weight, row in zip(weights, coefficients)
    )
    return max(-1.0, min(1.0, value / total))


class ComputationSignal:
    """Bounded ring buffer of measured computation samples."""

    def __init__(self, capacity: int = 512) -> None:
        self.capacity = max(16, int(capacity))
        self._samples: Deque[float] = deque(maxlen=self.capacity)

    def observe(self, value: float) -> bool:
        """Appends one measured value; rejects non-finite input."""
        try:
            number = float(value)
        except (TypeError, ValueError):
            return False
        if not math.isfinite(number):
            return False
        self._samples.append(number)
        return True

    def values(self, window: Optional[int] = None) -> List[float]:
        samples = list(self._samples)
        if window:
            samples = samples[-int(window):]
        return samples

    def __len__(self) -> int:
        return len(self._samples)

    def analyze(self, harmonics: int = 12, window: Optional[int] = 128) -> Dict[str, object]:
        """Returns the measured spectrum, or a not-ready payload until enough samples exist."""
        samples = self.values(window)
        if len(samples) < MIN_SAMPLES:
            return {
                "ready": False,
                "sample_count": len(samples),
                "required_samples": MIN_SAMPLES,
                "samples": [round(v, 6) for v in samples],
                "source": "measured",
            }
        spectra = dft(samples, harmonics=harmonics)
        return {
            "ready": True,
            **spectra,
            "required_samples": MIN_SAMPLES,
            "samples": [round(v, 6) for v in samples[-96:]],
            "harmonics": spectra["harmonics"],
        }


computation_signal = ComputationSignal()


def measure_microbenchmark(iterations: int = 4096) -> float:
    """Runs one real NumPy compute burst and returns its wall time in milliseconds."""
    started = time.perf_counter()
    values = np.arange(int(iterations), dtype=float) * 0.01
    _ = float(np.sin(values).sum())
    return (time.perf_counter() - started) * 1000.0
