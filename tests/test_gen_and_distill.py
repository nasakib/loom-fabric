"""Tests for local generation and distillation dataset building."""

from __future__ import annotations

import hashlib
import json

from loom.gen.image import generate_image
from loom.gen.video import generate_video
from loom.training.distill import DistillConfig, distill


def test_image_is_deterministic(tmp_path):
    a = generate_image("a purple loom", tmp_path / "a.png", size=(128, 128))
    b = generate_image("a purple loom", tmp_path / "b.png", size=(128, 128))
    assert a.exists() and b.exists()
    assert hashlib.sha256(a.read_bytes()).hexdigest() == hashlib.sha256(b.read_bytes()).hexdigest()
    assert a.stat().st_size > 1000


def test_video_gif_is_created(tmp_path):
    path = generate_video("orbiting rings", tmp_path / "clip.gif", seconds=0.4, fps=4, size=(96, 96))
    assert path.exists()
    assert path.read_bytes()[:6] in (b"GIF87a", b"GIF89a")
    assert path.stat().st_size > 1000


def test_distill_writes_and_dedupes(tmp_path):
    out = tmp_path / "data.jsonl"

    def fake_chat(prompt: str) -> str:
        return "answer to: " + prompt

    cfg = DistillConfig(teacher="fake-teacher", student="fake-student", count=3, out=out)
    first = distill(cfg, chat_fn=fake_chat)
    assert first["written"] == 3
    assert out.exists()
    rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 3
    assert all(row["teacher"] == "fake-teacher" for row in rows)

    second = distill(cfg, chat_fn=fake_chat)
    assert second["written"] == 0
    assert second["skipped_duplicates"] == 3
