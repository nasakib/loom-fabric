"""Measured Fourier analysis, spectral CAD geometry, and live visual endpoints."""

import math
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from loom.clothos.cad_kernel import generate_archetype_mesh, generate_fourier_mesh
from loom.visualization.fourier import (
    MIN_SAMPLES,
    ComputationSignal,
    dft,
    reconstruction,
    spectral_profile,
    waveform,
)


def _sine_signal(freq: int = 3, count: int = 64, amplitude: float = 5.0):
    t = np.linspace(0.0, 1.0, count, endpoint=False)
    return (amplitude * np.sin(2.0 * math.pi * freq * t)).tolist()


def test_dft_recovers_a_known_harmonic():
    spectrum = dft(_sine_signal(3, 64, 5.0), harmonics=8)
    assert spectrum['source'] == 'measured'
    assert spectrum['dominant_mode'] == 3
    row = next(r for r in spectrum['harmonics'] if r['mode'] == 3)
    assert row['amplitude'] == pytest.approx(5.0, abs=0.4)
    assert row['energy_fraction'] > 0.95


def test_reconstruction_tracks_the_measured_waveform():
    values = _sine_signal(2, 64, 3.0)
    harmonics = dft(values, harmonics=6)['harmonics']
    errors = [
        abs(reconstruction(harmonics, i / len(values)) - values[i])
        for i in range(len(values))
    ]
    assert max(errors) < 0.3
    assert len(waveform(harmonics, points=32)) == 32
    assert -1.0 <= spectral_profile(harmonics, 0.7) <= 1.0


def test_computation_signal_waits_for_enough_measured_samples():
    signal = ComputationSignal(capacity=32)
    for value in (1.0, 2.0, 3.0):
        assert signal.observe(value)
    assert signal.analyze()['ready'] is False
    assert signal.observe(4.0)
    assert signal.observe(float('nan')) is False
    analysis = signal.analyze(harmonics=2)
    assert analysis['ready'] is True
    assert analysis['sample_count'] == 4
    assert analysis['required_samples'] == MIN_SAMPLES


def test_fourier_mesh_is_a_closed_solid_with_positive_volume():
    harmonics = dft(_sine_signal(3, 64), harmonics=6)['harmonics']
    mesh = generate_fourier_mesh(harmonics, rings=12, segments=24)
    assert mesh['archetype'] == 'FOURIER_SPECTRAL_SOLID'
    assert mesh['model_type'] == 'fourier_spectral_solid'
    assert mesh['vertex_count'] > 100
    assert mesh['triangle_count'] > 100
    assert mesh['volume_mm3'] > 0.0
    assert mesh['surface_area_mm2'] > 0.0
    assert mesh['bounds']['x'][0] < 0.0 < mesh['bounds']['x'][1]
    assert mesh['bounds']['z'][0] < 0.0 < mesh['bounds']['z'][1]
    assert max(max(face) for face in mesh['faces']) < mesh['vertex_count']
    assert len(mesh['normals']) == mesh['triangle_count']


def test_fourier_archetype_refuses_to_invent_a_signal():
    with pytest.raises(ValueError):
        generate_archetype_mesh(archetype='fourier_spectral_solid')
    harmonics = dft(_sine_signal(2, 32), harmonics=4)['harmonics']
    mesh = generate_archetype_mesh(
        archetype='fourier',
        spectrum=harmonics,
        resolution=8,
    )
    assert mesh['model_type'] == 'fourier_spectral_solid'


def test_fourier_visual_endpoint_returns_live_spectrum_and_mesh():
    from loom.fabric.dashboard_server import app
    from loom.visualization.fourier import computation_signal

    computation_signal._samples.clear()
    client = TestClient(app, client=('127.0.0.1', 50000))
    payload = None
    for _ in range(6):
        response = client.get('/api/visual/fourier')
        assert response.status_code == 200
        payload = response.json()
        if payload.get('ready'):
            break
    assert payload is not None and payload['ready'] is True
    assert payload['signal']['source'] == 'measured'
    assert payload['instrumentation']['provenance'] == 'measured'
    assert payload['spectrum']['harmonics']
    assert payload['mesh']['triangle_count'] > 0
    assert payload['mesh']['volume_mm3'] > 0.0


def test_fourier_export_writes_stl_and_step(tmp_path, monkeypatch):
    from loom.fabric import dashboard_server
    from loom.visualization.fourier import computation_signal

    monkeypatch.setattr(dashboard_server, 'WORKSPACE_ROOT', tmp_path)
    computation_signal._samples.clear()
    client = TestClient(dashboard_server.app, client=('127.0.0.1', 50000))
    for _ in range(6):
        client.get('/api/visual/fourier')
    response = client.post(
        '/api/visual/fourier/export',
        json={'harmonics': 8, 'resolution': 10},
    )
    assert response.status_code == 200
    body = response.json()
    stl_path = tmp_path / 'artifacts' / 'art' / Path(body['artifact']['stl_url']).name
    step_path = tmp_path / 'artifacts' / 'art' / Path(body['artifact']['step_url']).name
    assert stl_path.exists() and stl_path.stat().st_size > 84
    assert step_path.exists() and 'ISO-10303-21' in step_path.read_text(encoding='utf-8')


def test_fourier_visual_requires_a_token_off_loopback():
    from loom.fabric.dashboard_server import app

    remote = TestClient(app, client=('203.0.113.9', 50000))
    assert remote.get('/api/visual/fourier').status_code == 401


def test_dashboard_cad_workbench_offers_the_fourier_solid():
    from loom.fabric.dashboard_server import app

    client = TestClient(app, client=('127.0.0.1', 50000))
    html = client.get('/').text
    assert 'Fourier Spectral' in html
    assert 'loadFourierCadMesh' in html
    assert '/api/visual/fourier/export' in html

