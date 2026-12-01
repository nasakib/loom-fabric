"""Brand surface tests: wordmark, palette gating, header, credits."""

from __future__ import annotations

from pathlib import Path

from loom import brand


def test_banner_identity_is_plain_without_colour(monkeypatch):
    monkeypatch.setenv("NO_COLOR", "1")
    text = brand.banner()
    assert "W E F T" in text
    assert brand.VERSION in text
    assert brand.TAGLINE in text
    assert "\x1b[" not in text


def test_banner_uses_ansi_when_enabled():
    text = brand.banner(enabled=True)
    assert "\x1b[" in text
    assert "38;5;99" in text  # violet


def test_prompt_carries_the_slug():
    assert brand.prompt(enabled=False).strip() == "weft ›"


def test_session_header_reports_the_run(tmp_path):
    text = brand.session_header(
        session_id="20261201-145155-abc123",
        provider="ryzen",
        model="qwen2.5-coder:7b",
        permission="read-only",
        workspace=tmp_path,
        enabled=False,
    )
    for token in ("20261201-145155-abc123", "ryzen", "qwen2.5-coder:7b", "read-only", str(tmp_path)):
        assert token in text


def test_about_names_owner_license_and_lineage():
    text = brand.about(enabled=False)
    assert brand.PRODUCT in text
    assert brand.OWNER in text
    assert brand.LICENSE in text
    assert "Claude Code" in text
    assert "Ollama" in text
    assert "Textual" in text
    for name, _ in brand.CREDITS:
        assert name in text


def test_ascii_fallback_for_legacy_streams():
    class Legacy:
        encoding = "ascii"

    assert brand._safe("© ▌ ›", Legacy()) == "(c) | >"


def test_entry_points_declare_brand_and_alias():
    pyproject = (Path(__file__).resolve().parents[1] / "pyproject.toml").read_text(encoding="utf-8")
    assert 'weft = "loom.harness.cli:main"' in pyproject
    assert 'loomagent = "loom.harness.cli:main"' in pyproject
    assert 'loomcode = "loom.harness.cli:main"' not in pyproject


def test_cli_app_is_branded():
    from loom.harness.cli import app

    assert app.info.name == brand.SLUG
    assert brand.PRODUCT in (app.info.help or "")
