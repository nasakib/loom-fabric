"""Directory traversal is bounded and ignores generated trees."""

import time

from loom.clothos.text.file_traverser import traverse_directory


def test_traversal_skips_generated_directories_and_symlinks(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text("print('ok')\n", encoding="utf-8")
    (tmp_path / ".venv").mkdir()
    (tmp_path / ".venv" / "ignored.py").write_text("bad\n", encoding="utf-8")
    link = tmp_path / "src" / "linked.py"
    try:
        link.symlink_to(tmp_path / "src" / "main.py")
    except OSError:
        pass

    result = traverse_directory(tmp_path, max_seconds=2)
    assert result["total_files"] == 1
    assert result["files_sample"][0]["rel_path"] == "src/main.py"


def test_traversal_honours_its_time_budget(tmp_path):
    for index in range(200):
        (tmp_path / f"file-{index}.py").write_text("x = 1\n", encoding="utf-8")
    started = time.monotonic()
    result = traverse_directory(tmp_path, max_seconds=0.1)
    assert time.monotonic() - started < 2
    assert result["total_files"] <= 200
