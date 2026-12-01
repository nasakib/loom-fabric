"""Brand identity for Weft, the Loom Fabric coding harness.

One place to rename the product, change the accent, or update attribution.
Everything user-facing (banner, session header, prompt, about) reads from here.
"""

from __future__ import annotations

import os
import sys
from typing import List, Optional, Tuple

PRODUCT = "Weft"
SLUG = "weft"
VERSION = "1.0.0"
TAGLINE = "Loom Fabric Harness"
COMPANY = "ClothOS"
OWNER = "Najmos Sakib"
COPYRIGHT = "© 2026 Najmos Sakib"
LICENSE = "AGPL-3.0"
MARKS = "Weft™ branding and marks. All rights reserved."
LEGACY_NAMES = ("loomcode",)

# Purple accents (256-colour codes, safe on stock Windows terminals).
VIOLET = 99
LAVENDER = 141
PLUM = 98
MUTED = 60
INK = 250

CSI = "\x1b["
RESET = CSI + "0m"

_ASCII_MAP = {
    "▌": "|",
    "─": "-",
    "·": "-",
    "©": "(c)",
    "™": "(tm)",
    "›": ">",
}

CREDITS: Tuple[Tuple[str, str], ...] = (
    ("Anthropic · Claude Code", "tool-loop and permission design lineage (studied via the free-code source snapshot)"),
    ("Ollama", "local inference runtime and the native tool-calling protocol"),
    ("OpenAI-compatible APIs", "OpenRouter, vLLM, and llama.cpp server interoperability"),
    ("Qwen · DeepSeek · Meta", "open-weight model families exercised against the harness"),
    ("Textual · Rich · Typer", "terminal UI, output formatting, and CLI ergonomics"),
    ("httpx", "HTTP transport"),
    ("Model Context Protocol", "standard for external tool servers"),
)


def color_enabled(stream: Optional[object] = None) -> bool:
    """True when ANSI colour should be emitted."""
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("WEFT_NO_COLOR") == "1":
        return False
    target = stream if stream is not None else sys.stdout
    try:
        return bool(target.isatty())  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001 - non-tty streams simply stay plain
        return False


def paint(text: str, code: int, bold: bool = False, enabled: Optional[bool] = None) -> str:
    """Wraps text in a purple 256-colour sequence when colour is enabled."""
    if enabled is None:
        enabled = color_enabled()
    if not enabled:
        return text
    prefix = CSI + ("1;" if bold else "") + f"38;5;{code}m"
    return prefix + text + RESET


def _safe(text: str, stream: Optional[object] = None) -> str:
    """Degrades glyphs the target stream cannot encode (e.g. cp1252 consoles)."""
    target = stream if stream is not None else sys.stdout
    encoding = getattr(target, "encoding", None) or "utf-8"
    try:
        text.encode(encoding)
        return text
    except (UnicodeEncodeError, LookupError):
        for glyph, replacement in _ASCII_MAP.items():
            text = text.replace(glyph, replacement)
        return text


def banner(enabled: Optional[bool] = None) -> str:
    """Product wordmark shown on startup and by --version."""
    bar = paint("▌", VIOLET, enabled=enabled)
    word = paint(" ".join(PRODUCT.upper()), VIOLET, bold=True, enabled=enabled)
    sub = paint(f"{TAGLINE}  ·  v{VERSION}", INK, enabled=enabled)
    owner = paint(f"{COMPANY}  ·  {OWNER}", MUTED, enabled=enabled)
    return _safe("\n".join(["", f"  {bar} {word}", f"  {bar} {sub}", f"  {bar} {owner}", ""]))


def session_header(
    *,
    session_id: str,
    provider: str,
    model: str,
    permission: str,
    workspace: object,
    enabled: Optional[bool] = None,
) -> str:
    """Aligned session summary printed once per conversation."""
    title = paint(f"{PRODUCT} {VERSION}", VIOLET, bold=True, enabled=enabled)
    line = paint("─" * 64, MUTED, enabled=enabled)
    label = lambda text: paint(f"{text:<11}", MUTED, enabled=enabled)  # noqa: E731
    value = lambda text: paint(str(text), INK, enabled=enabled)  # noqa: E731
    provider_cell = paint(f"{provider:<12}", INK, enabled=enabled)
    permission_cell = paint(f"{permission:<12}", INK, enabled=enabled)
    return _safe(
        "\n".join(
            [
                "",
                f"  {title}  {paint(TAGLINE, MUTED, enabled=enabled)}",
                f"  {line}",
                f"  {label('session')}{value(session_id)}",
                f"  {label('provider')}{provider_cell} {label('model')}{value(model)}",
                f"  {label('permission')}{permission_cell} {label('workspace')}{value(workspace)}",
                "",
            ]
        )
    )


def prompt(enabled: Optional[bool] = None) -> str:
    """Interactive input prompt."""
    return _safe(paint(f"{SLUG} › ", VIOLET, bold=True, enabled=enabled))


def credits() -> List[str]:
    """Rendered attribution lines."""
    width = max(len(name) for name, _ in CREDITS) + 2
    return [f"  {name:<{width}}{note}" for name, note in CREDITS]


def about(enabled: Optional[bool] = None) -> str:
    """Version, ownership, license, and lineage."""
    head = "\n".join(
        [
            "",
            f"  {paint(f'{PRODUCT} {VERSION}', VIOLET, bold=True, enabled=enabled)}  "
            f"{paint(TAGLINE, MUTED, enabled=enabled)}",
            f"  {paint(COPYRIGHT, INK, enabled=enabled)}  ·  {paint(COMPANY, INK, enabled=enabled)}",
            f"  {paint(MARKS, MUTED, enabled=enabled)}",
            f"  {paint('Source license: ' + LICENSE, MUTED, enabled=enabled)}",
            "",
            f"  {paint('Lineage and credits', VIOLET, bold=True, enabled=enabled)}",
        ]
    )
    return _safe("\n".join([head, *credits(), ""]))
