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



def _seed_measured_signal(count: int = 6) -> None:
    from loom.visualization.fourier import computation_signal

    computation_signal._samples.clear()
    for value in range(1, count + 1):
        computation_signal.observe(float(value))


def test_spectral_drift_reports_modal_and_dominant_change():
    from loom.visualization.fourier import spectral_drift

    baseline = [{'mode': 2, 'amplitude': 5.0}, {'mode': 3, 'amplitude': 1.0}]
    current = [{'mode': 2, 'amplitude': 1.0}, {'mode': 3, 'amplitude': 6.0}]
    drift = spectral_drift(baseline, current)
    assert drift['dominant_mode_baseline'] == 2
    assert drift['dominant_mode_current'] == 3
    assert drift['dominant_shifted'] is True
    assert drift['total_drift'] == pytest.approx(9.0 / 7.0, abs=1e-6)
    assert [row['mode'] for row in drift['modes']] == [2, 3]


def test_instrument_names_reject_paths():
    from loom.visualization.fourier import validate_instrument_name

    assert validate_instrument_name('  morning baseline ') == 'morning baseline'
    for bad in ('../escape', '', 'a/b', 'x' * 60):
        with pytest.raises(ValueError):
            validate_instrument_name(bad)


def test_instrument_store_round_trip(tmp_path):
    from loom.visualization.fourier import InstrumentStore

    store = InstrumentStore(tmp_path / 'instruments.json', limit=2)
    harmonics = [{'mode': 2, 'amplitude': 3.5, 'phase': 0.4}, {'mode': 5, 'amplitude': 0.75, 'phase': -1.1}]
    record = store.save('baseline', harmonics, {'cpu_percent': 12.5})
    assert record['provenance'] == 'measured'
    assert store.list()[0]['name'] == 'baseline'
    saved = store.get('baseline')
    assert saved['harmonics'][0]['amplitude'] == pytest.approx(3.5)
    assert store.save('second', harmonics)
    assert store.save('third', harmonics)
    assert [row['name'] for row in store.list()] == ['second', 'third']
    assert store.drift('second', harmonics)['total_drift'] == pytest.approx(0.0, abs=1e-9)
    assert store.delete('second') is True
    assert store.delete('second') is False
    assert store.get('missing') is None


def test_instrument_endpoints_save_list_drift_and_delete(tmp_path, monkeypatch):
    from loom.fabric import dashboard_server
    from loom.visualization.fourier import InstrumentStore

    store = InstrumentStore(tmp_path / 'instruments.json')
    monkeypatch.setattr(dashboard_server, '_fourier_store', lambda: store)
    _seed_measured_signal()

    client = TestClient(dashboard_server.app, client=('127.0.0.1', 50000))
    assert client.get('/api/visual/fourier/instruments').json() == {'instruments': []}

    saved = client.post('/api/visual/fourier/instruments', json={'name': 'baseline', 'harmonics': 6})
    assert saved.status_code == 200
    assert saved.json()['instrument']['name'] == 'baseline'

    listed = client.get('/api/visual/fourier/instruments').json()['instruments']
    assert [row['name'] for row in listed] == ['baseline']

    drift = client.get('/api/visual/fourier/instruments/baseline/drift?harmonics=6')
    assert drift.status_code == 200
    assert drift.json()['ready'] is True

    assert client.get('/api/visual/fourier/instruments/nope/drift').status_code == 404
    assert client.post('/api/visual/fourier/instruments', json={'name': '../evil'}).status_code == 400
    assert client.delete('/api/visual/fourier/instruments/baseline').status_code == 200
    assert client.delete('/api/visual/fourier/instruments/baseline').status_code == 404


def test_fourier_cli_saves_drifts_and_exports(tmp_path, monkeypatch):
    from typer.testing import CliRunner

    from loom.harness.cli import app as cli
    from loom.visualization.fourier import InstrumentStore

    store = InstrumentStore(tmp_path / 'instruments.json')
    monkeypatch.setattr('loom.harness.fourier_cmd._store', lambda: store)
    runner = CliRunner()

    saved = runner.invoke(cli, ['fourier', 'save', 'cli-baseline'])
    assert saved.exit_code == 0, saved.output
    listed = runner.invoke(cli, ['fourier', 'list'])
    assert 'cli-baseline' in listed.output

    drift = runner.invoke(cli, ['fourier', 'drift', 'cli-baseline'])
    assert drift.exit_code == 0, drift.output
    assert 'drift' in drift.output

    stem = tmp_path / 'out' / 'spectral'
    exported = runner.invoke(cli, ['fourier', 'export', '--out', str(stem), '--resolution', '6'])
    assert exported.exit_code == 0, exported.output
    assert stem.with_suffix('.stl').exists()
    assert 'ISO-10303-21' in stem.with_suffix('.step').read_text(encoding='utf-8')

    deleted = runner.invoke(cli, ['fourier', 'delete', 'cli-baseline'])
    assert deleted.exit_code == 0
    assert runner.invoke(cli, ['fourier', 'drift', 'cli-baseline']).exit_code == 1

