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

import json
import math
import re
import time
from collections import deque
from pathlib import Path
from typing import Any, Callable, Deque, Dict, List, Optional, Sequence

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


def measured_observation(harmonics: int = 10, warmup: int = 3) -> Dict[str, Any]:
    """Records one measured computation sample set and returns its analysis.

    A fresh process has an empty ring buffer; ``warmup`` extra observations are
    recorded first so a headless caller gets a spectrum immediately. Every
    sample is a real measurement taken at call time.
    """
    import psutil

    from loom import metrics

    def _record() -> None:
        cpu = float(psutil.cpu_percent(interval=None))
        burst_ms = measure_microbenchmark()
        latencies = metrics.recent_latencies(32)
        latency_ms = (sum(latencies) / len(latencies)) * 1000.0 if latencies else 0.0
        computation_signal.observe(cpu)
        computation_signal.observe(burst_ms)
        if latencies:
            computation_signal.observe(latency_ms)

    for _ in range(max(0, int(warmup))):
        _record()
    _record()

    cpu = float(psutil.cpu_percent(interval=None))
    burst_ms = measure_microbenchmark()
    latencies = metrics.recent_latencies(32)
    latency_ms = (sum(latencies) / len(latencies)) * 1000.0 if latencies else 0.0

    analysis = computation_signal.analyze(harmonics=harmonics)
    analysis["instrumentation"] = {
        "cpu_percent": round(cpu, 3),
        "numpy_burst_ms": round(burst_ms, 4),
        "mean_request_latency_ms": round(latency_ms, 4),
        "sample_count": len(computation_signal),
        "provenance": "measured",
    }
    return analysis


def measure_microbenchmark(iterations: int = 4096) -> float:
    """Runs one real NumPy compute burst and returns its wall time in milliseconds."""
    started = time.perf_counter()
    values = np.arange(int(iterations), dtype=float) * 0.01
    _ = float(np.sin(values).sum())
    return (time.perf_counter() - started) * 1000.0


# ---------------------------------------------------------------------------
# Fourier CAD instruments: named saves and spectral drift
# ---------------------------------------------------------------------------

_INSTRUMENT_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._-]{0,47}$")


def validate_instrument_name(name: str) -> str:
    """Returns a safe instrument name or raises ValueError."""
    clean = (name or "").strip()
    if not _INSTRUMENT_NAME.match(clean):
        raise ValueError(
            "instrument names must be 1-48 characters of letters, digits, spaces, dots, underscores or hyphens"
        )
    return clean


def spectral_drift(
    baseline: Sequence[Dict[str, Any]],
    current: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    """Compares two measured spectra by modal energy and returns per-mode drift."""
    base = {int(row['mode']): float(row['amplitude']) for row in baseline}
    now = {int(row['mode']): float(row['amplitude']) for row in current}
    modes = sorted(set(base) | set(now))
    rows: List[Dict[str, float]] = []
    absolute = 0.0
    base_total = 0.0
    now_total = 0.0
    for mode in modes:
        before = base.get(mode, 0.0)
        after = now.get(mode, 0.0)
        absolute += abs(after - before)
        base_total += before
        now_total += after
        rows.append(
            {
                'mode': mode,
                'baseline': round(before, 6),
                'current': round(after, 6),
                'delta': round(after - before, 6),
            }
        )
    denominator = max(base_total, now_total, 1e-12)
    dominant_before = max(base, key=lambda m: base[m]) if base else 0
    dominant_after = max(now, key=lambda m: now[m]) if now else 0
    return {
        'modes': rows,
        'total_drift': round(absolute / denominator, 6),
        'dominant_mode_baseline': dominant_before,
        'dominant_mode_current': dominant_after,
        'dominant_shifted': dominant_before != dominant_after,
    }


class InstrumentStore:
    """Persists named captures of the measured spectrum so drift can be tracked."""

    def __init__(self, path: Optional[Path] = None, limit: int = 24) -> None:
        from loom.paths import state_dir

        self.path = Path(path) if path else state_dir() / 'fourier_instruments.json'
        self.limit = max(1, int(limit))

    def _load(self) -> List[Dict[str, Any]]:
        if not self.path.exists():
            return []
        try:
            data = json.loads(self.path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            return []
        return [row for row in data if isinstance(row, dict)] if isinstance(data, list) else []

    def _save(self, rows: List[Dict[str, Any]]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(rows[-self.limit:], indent=2) + '\n', encoding='utf-8')

    def save(
        self,
        name: str,
        harmonics: Sequence[Dict[str, Any]],
        instrumentation: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Stores a capture, replacing any previous capture with the same name."""
        clean = validate_instrument_name(name)
        if not harmonics:
            raise ValueError('a non-empty measured spectrum is required')
        record = {
            'name': clean,
            'captured_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
            'harmonics': [
                {
                    'mode': int(row['mode']),
                    'amplitude': round(float(row['amplitude']), 6),
                    'phase': round(float(row['phase']), 6),
                }
                for row in harmonics
            ],
            'instrumentation': dict(instrumentation or {}),
            'provenance': 'measured',
        }
        rows = [row for row in self._load() if row.get('name') != clean]
        rows.append(record)
        self._save(rows)
        return record

    def list(self) -> List[Dict[str, Any]]:
        return [
            {
                'name': row.get('name'),
                'captured_at': row.get('captured_at'),
                'harmonics': len(row.get('harmonics') or []),
                'provenance': row.get('provenance'),
            }
            for row in self._load()
        ]

    def get(self, name: str) -> Optional[Dict[str, Any]]:
        clean = validate_instrument_name(name)
        for row in self._load():
            if row.get('name') == clean:
                return row
        return None

    def delete(self, name: str) -> bool:
        clean = validate_instrument_name(name)
        rows = self._load()
        kept = [row for row in rows if row.get('name') != clean]
        if len(kept) == len(rows):
            return False
        self._save(kept)
        return True

    def drift(self, name: str, current: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
        """Drifts the named capture against the current measured spectrum."""
        baseline = self.get(name)
        if baseline is None:
            raise KeyError(name)
        return spectral_drift(baseline.get('harmonics') or [], current)


def instrument_store(path: Optional[Path] = None) -> InstrumentStore:
    return InstrumentStore(path)

# The store is created lazily so importing the module never touches the state dir.
instrument_store_factory: Callable[..., InstrumentStore] = instrument_store

