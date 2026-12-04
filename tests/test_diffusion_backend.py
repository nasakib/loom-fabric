"""Diffusion backend gating, cache resolution, provenance, and CLI."""

from pathlib import Path

import pytest
from PIL import Image
from typer.testing import CliRunner

from loom.cli.main import cli as loom_cli
from loom.gen import diffusion
from loom.gen.image import render_image


class _FakePipeline:
    def __call__(self, **kwargs):
        width = kwargs['width']
        height = kwargs['height']

        class _Result:
            images = [Image.new('RGB', (width, height), (12, 34, 56))]

        return _Result()


class _FakeGenerator:
    def __init__(self, device=None):
        self.device = device
        self.seed = None

    def manual_seed(self, seed):
        self.seed = seed


class _FakeTorch:
    Generator = _FakeGenerator


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    diffusion.clear_pipeline_cache()
    for name in (
        'LOOM_DIFFUSION',
        'LOOM_DIFFUSION_MODEL',
        'LOOM_DIFFUSION_DEVICE',
        'LOOM_DIFFUSION_DTYPE',
        'LOOM_DIFFUSION_STEPS',
        'LOOM_DIFFUSION_GUIDANCE',
        'LOOM_DIFFUSION_OFFLINE',
        'HF_HOME',
        'HUGGINGFACE_HUB_CACHE',
    ):
        monkeypatch.delenv(name, raising=False)
    yield


def _cache_snapshot(root: Path, model: str = diffusion.DEFAULT_MODEL) -> Path:
    snapshot = diffusion.model_cache_dir(model, root) / 'snapshots' / 'abc123'
    snapshot.mkdir(parents=True)
    (snapshot / 'model_index.json').write_text('{}', encoding='utf-8')
    return snapshot


def test_model_ids_reject_paths_urls_and_nesting():
    assert diffusion.validate_model_id('segmind/tiny-sd') == 'segmind/tiny-sd'
    for bad in ('', 'owner', '../escape', 'owner/../../x', 'https://hf.co/a/b', 'a/b/c', 'owner/name with space'):
        with pytest.raises(ValueError):
            diffusion.validate_model_id(bad)


def test_cache_detection_requires_a_real_snapshot(tmp_path):
    assert diffusion.is_cached('owner/demo', tmp_path) is False
    snapshot = diffusion.model_cache_dir('owner/demo', tmp_path) / 'snapshots' / 'rev'
    snapshot.mkdir(parents=True)
    assert diffusion.is_cached('owner/demo', tmp_path) is False
    (snapshot / 'model_index.json').write_text('{}', encoding='utf-8')
    assert diffusion.is_cached('owner/demo', tmp_path) is True


def test_status_names_missing_packages(monkeypatch, tmp_path):
    monkeypatch.setenv('HF_HOME', str(tmp_path))
    monkeypatch.setenv('LOOM_DIFFUSION', '1')
    monkeypatch.setattr(diffusion, 'missing_packages', lambda: ['torch'])
    state = diffusion.status()
    assert state['missing_packages'] == ['torch']
    assert state['enabled'] is True  # the gate is on; the runtime is not usable
    assert state['usable'] is False
    assert 'pip install -e' in state['reason']


def test_auto_requires_a_cached_model(monkeypatch, tmp_path):
    monkeypatch.setenv('HF_HOME', str(tmp_path))
    monkeypatch.setattr(diffusion, 'missing_packages', lambda: [])
    assert diffusion.status()['enabled'] is False
    _cache_snapshot(tmp_path / 'hub')
    monkeypatch.setenv('LOOM_DIFFUSION', 'auto')
    state = diffusion.status()
    assert state['cached'] is True
    assert state['enabled'] is True


def test_render_image_falls_back_to_procedural_with_a_reason(tmp_path):
    result = render_image('a quiet test field', tmp_path / 'out.png', size=(128, 128))
    assert result['provenance'] == 'procedural'
    assert 'disabled' in result['reason']
    assert Path(result['png_file']).exists()
    assert Image.open(result['png_file']).size == (128, 128)


def test_render_image_uses_the_model_when_forced(monkeypatch, tmp_path):
    monkeypatch.setattr(diffusion, 'missing_packages', lambda: [])
    monkeypatch.setattr(diffusion, '_load_pipeline', lambda *a, **k: _FakePipeline())
    monkeypatch.setattr(diffusion, '_torch', lambda: _FakeTorch())
    monkeypatch.setenv('LOOM_DIFFUSION_DTYPE', 'float32')

    result = render_image(
        'a model render',
        tmp_path / 'model.png',
        size=(256, 256),
        seed=7,
        backend='diffusion',
        steps=3,
        model='owner/demo',
    )
    assert result['provenance'] == 'diffusion'
    assert result['model'] == 'owner/demo'
    assert result['seed'] == 7
    assert result['steps'] == 3
    assert result['pipeline_class'] == '_FakePipeline'
    assert result['device'] == 'cpu'
    assert Path(result['png_file']).exists()
    assert Image.open(result['png_file']).size == (256, 256)


def test_offline_mode_refuses_to_download(monkeypatch, tmp_path):
    monkeypatch.setenv('HF_HOME', str(tmp_path))
    monkeypatch.setenv('LOOM_DIFFUSION_OFFLINE', '1')
    monkeypatch.setattr(diffusion, 'missing_packages', lambda: [])
    with pytest.raises(diffusion.DiffusionUnavailable, match='offline'):
        diffusion.generate_image('x', tmp_path / 'x.png', device='cpu', force=True)


def test_missing_runtime_raises_actionable_error(monkeypatch, tmp_path):
    monkeypatch.setattr(diffusion, 'missing_packages', lambda: ['diffusers'])
    with pytest.raises(diffusion.DiffusionUnavailable, match='pip install'):
        diffusion.generate_image('x', tmp_path / 'x.png', device='cpu', force=True)


def test_cli_reports_backend_and_renders_procedurally(tmp_path):
    runner = CliRunner()
    status = runner.invoke(loom_cli, ['gen', 'backend', '--json'])
    assert status.exit_code == 0
    assert '"provenance": "diffusion"' in status.output or 'provenance' in status.output

    target = tmp_path / 'cli.png'
    rendered = runner.invoke(
        loom_cli,
        ['gen', 'image', 'a tiny procedural plate', '--backend', 'procedural', '--size', '64', '-o', str(target)],
    )
    assert rendered.exit_code == 0, rendered.output
    assert target.exists()


def test_cli_fails_cleanly_when_the_runtime_is_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(diffusion, 'missing_packages', lambda: ['torch'])
    runner = CliRunner()
    result = runner.invoke(
        loom_cli,
        ['gen', 'image', 'x', '--backend', 'diffusion', '--size', '64', '-o', str(tmp_path / 'x.png')],
    )
    assert result.exit_code == 1
    assert 'pip install' in result.output


@pytest.mark.integration
def test_real_model_generates_a_png_when_requested(tmp_path):
    """Opt-in proof: requires LOOM_TEST_DIFFUSION=1, the extra, and the model."""
    import os

    if os.environ.get('LOOM_TEST_DIFFUSION') != '1':
        pytest.skip('set LOOM_TEST_DIFFUSION=1 to run the real model')
    pytest.importorskip('torch')
    pytest.importorskip('diffusers')
    result = diffusion.generate_image('a test lighthouse', tmp_path / 'real.png', size=(256, 256), steps=2, force=True)
    assert result['provenance'] == 'diffusion'
    assert Path(result['png_file']).exists()
