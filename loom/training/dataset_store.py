"""Versioned, deduplicated training-data store for continual refinement.

Every accepted row is hashed and stored once with its source label. Builds are
snapshotted under versions/ with a manifest, so new data can be added over time
without losing what a model was trained on.

Supported input rows:
  - {"messages": [{role, content}, ...]}
  - {"prompt": ..., "response": ...} (also instruction/output, question/answer)
  - {"text": "<already ChatML-formatted>"}
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence

from loom.training.finetune import normalize_record

STORE_DIR = Path("data/training/store")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _chatml(messages: Sequence[Dict[str, str]]) -> str:
    parts: List[str] = []
    for message in messages:
        parts.append(f"<|im_start|>{message['role']}\n{message['content']}<|im_end|>")
    return "\n".join(parts)


def _digest(payload: str) -> str:
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _iter_rows(path: Path) -> Iterable[Dict[str, Any]]:
    if path.suffix.lower() == ".jsonl":
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.strip():
                try:
                    yield json.loads(line)
                except json.JSONDecodeError:
                    continue
    elif path.suffix.lower() == ".json":
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return
        if isinstance(data, list):
            for row in data:
                if isinstance(row, dict):
                    yield row
        elif isinstance(data, dict) and isinstance(data.get("data"), list):
            for row in data["data"]:
                if isinstance(row, dict):
                    yield row


def _expand(paths: Sequence[str | Path]) -> List[Path]:
    files: List[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            files.extend(sorted(p for p in path.rglob("*.jsonl") if p.is_file()))
            files.extend(sorted(p for p in path.rglob("*.json") if p.is_file()))
        elif path.is_file():
            files.append(path)
    return files


class DatasetStore:
    def __init__(self, root: Path | str = STORE_DIR) -> None:
        self.root = Path(root)
        self.records_path = self.root / "records.jsonl"
        self.catalog_path = self.root / "catalog.json"
        self.versions_dir = self.root / "versions"

    def _load(self) -> List[Dict[str, Any]]:
        if not self.records_path.exists():
            return []
        rows = []
        for line in self.records_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        return rows

    def add(self, paths: Sequence[str | Path], source: str) -> Dict[str, int]:
        self.root.mkdir(parents=True, exist_ok=True)
        existing = {row["sha256"] for row in self._load()}
        added = duplicates = rejected = 0
        new_rows: List[Dict[str, Any]] = []
        for file in _expand(paths):
            for row in _iter_rows(file):
                messages = normalize_record(row)
                text = row.get("text") if isinstance(row.get("text"), str) else None
                if messages is None and not (text and text.strip()):
                    rejected += 1
                    continue
                payload = json.dumps(messages, sort_keys=True, ensure_ascii=False) if messages else text.strip()
                digest = _digest(payload)
                if digest in existing:
                    duplicates += 1
                    continue
                existing.add(digest)
                record: Dict[str, Any] = {
                    "sha256": digest,
                    "source": source,
                    "added_at": _now(),
                    "kind": "chat" if messages else "text",
                }
                if messages:
                    record["messages"] = messages
                else:
                    record["text"] = text.strip()
                new_rows.append(record)
                added += 1

        if new_rows:
            with self.records_path.open("a", encoding="utf-8") as handle:
                for row in new_rows:
                    handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        self._write_catalog()
        return {"added": added, "duplicates": duplicates, "rejected": rejected}

    def status(self) -> Dict[str, Any]:
        rows = self._load()
        by_source: Dict[str, int] = {}
        for row in rows:
            source = row.get("source", "unknown")
            by_source[source] = by_source.get(source, 0) + 1
        versions = sorted(p.name for p in self.versions_dir.glob("*") if p.is_dir()) if self.versions_dir.exists() else []
        return {"total": len(rows), "sources": by_source, "versions": versions[-5:]}

    def _write_catalog(self) -> None:
        status = self.status()
        catalog = {"updated": _now(), **status}
        self.catalog_path.write_text(json.dumps(catalog, indent=2), encoding="utf-8")

    def build(self, out_dir: Path | str, *, val_ratio: float = 0.05) -> Dict[str, Any]:
        rows = self._load()
        if not rows:
            raise ValueError("dataset store is empty; add data first")
        val_ratio = max(0.0, min(0.5, float(val_ratio)))
        target = Path(out_dir)
        target.mkdir(parents=True, exist_ok=True)

        train_chat: List[Dict[str, Any]] = []
        eval_chat: List[Dict[str, Any]] = []
        train_text: List[Dict[str, str]] = []
        eval_text: List[Dict[str, str]] = []

        for row in rows:
            bucket = int(row["sha256"][:8], 16) / 0xFFFFFFFF
            is_val = bucket < val_ratio
            if row["kind"] == "chat":
                item = {"messages": row["messages"]}
                (eval_chat if is_val else train_chat).append(item)
                text = _chatml(row["messages"])
            else:
                text = row["text"]
            (eval_text if is_val else train_text).append({"text": text})

        _write_jsonl(target / "train_chat.jsonl", train_chat)
        _write_jsonl(target / "eval_chat.jsonl", eval_chat)
        _write_jsonl(target / "train_text.jsonl", train_text)
        _write_jsonl(target / "eval_text.jsonl", eval_text)
        # loom-train expects these names with a text field
        _write_jsonl(target / "train.jsonl", train_text)
        _write_jsonl(target / "eval.jsonl", eval_text)

        manifest = {
            "created": _now(),
            "records": len(rows),
            "train": len(train_text),
            "eval": len(eval_text),
            "train_chat": len(train_chat),
            "val_ratio": val_ratio,
            "sources": self.status()["sources"],
            "hashes": {name: _file_hash(target / name) for name in ("train.jsonl", "eval.jsonl")},
        }
        (target / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        self.versions_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
        pointer = self.versions_dir / stamp
        pointer.mkdir(parents=True, exist_ok=True)
        (pointer / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        self._write_catalog()
        return {"out": str(target), **manifest}


def _write_jsonl(path: Path, rows: List[Dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def _file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()
