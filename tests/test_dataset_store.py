"""Tests for the versioned continual training-data store."""

from __future__ import annotations

import json

from loom.training.dataset_store import DatasetStore


def _write(path, rows):
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")


def test_add_dedupe_status_and_build(tmp_path):
    source = tmp_path / "rows.jsonl"
    _write(source, [
        {"prompt": "what is a loom?", "response": "a weaving machine"},
        {"prompt": "what is a loom?", "response": "a weaving machine"},
        {"text": "<|im_start|>user\nhi<|im_end|>"},
        {"nonsense": True},
    ])
    store = DatasetStore(tmp_path / "store")
    result = store.add([source], source="weaver")
    assert result == {"added": 2, "duplicates": 1, "rejected": 1}

    status = store.status()
    assert status["total"] == 2
    assert status["sources"]["weaver"] == 2

    out = tmp_path / "build"
    manifest = store.build(out, val_ratio=0.0)
    assert manifest["train"] == 2 and manifest["eval"] == 0
    assert (out / "train.jsonl").exists()
    assert (out / "train_chat.jsonl").exists()
    assert json.loads((out / "train.jsonl").read_text(encoding="utf-8").splitlines()[0])["text"].startswith("<|im_start|>")

    more = tmp_path / "more.jsonl"
    _write(more, [{"messages": [{"role": "user", "content": "x"}, {"role": "assistant", "content": "y"}]}])
    assert store.add([more], source="manual")["added"] == 1
    assert store.status()["total"] == 3
    assert store.build(tmp_path / "build2", val_ratio=0.0)["train"] == 3
    assert len(store.status()["versions"]) == 2
