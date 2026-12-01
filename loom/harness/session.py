"""Append-only, redacted session transcripts for the ClothOS harness."""

from __future__ import annotations

import json
import re
import secrets
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

SECRET_PATTERNS = [
    re.compile(r"\bsk-[A-Za-z0-9]{16,}\b"),
    re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(r"(?i)\b(bearer)\s+[A-Za-z0-9._-]{16,}"),
    re.compile(r"(?i)(api[_-]?key|token|secret)\s*[:=]\s*['\"]?([A-Za-z0-9._-]{16,})"),
]


def redact(text: str) -> str:
    """Removes common credential shapes before text is written to disk."""
    if not text:
        return text
    result = text
    for pattern in SECRET_PATTERNS:
        if pattern.groups >= 2:
            result = pattern.sub(lambda m: m.group(1) + ": [REDACTED]", result)
        elif pattern.groups == 1:
            result = pattern.sub(lambda m: m.group(1) + " [REDACTED]", result)
        else:
            result = pattern.sub("[REDACTED]", result)
    return result


def new_session_id() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return f"{stamp}-{secrets.token_hex(3)}"


@dataclass
class Session:
    session_id: str
    path: Path
    model: str
    workspace: str

    def append(self, role: str, content: str = "", **meta: Any) -> None:
        record = {
            "ts": round(time.time(), 3),
            "role": role,
            "content": redact(content or ""),
            **{k: redact(v) if isinstance(v, str) else v for k, v in meta.items()},
        }
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    def read(self) -> List[Dict[str, Any]]:
        if not self.path.exists():
            return []
        records: List[Dict[str, Any]] = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return records

    def history(self) -> List[Dict[str, Any]]:
        """Returns chat history suitable for the model."""
        messages: List[Dict[str, Any]] = []
        for record in self.read():
            role = record.get("role")
            if role in ("user", "assistant") and record.get("content"):
                messages.append({"role": role, "content": record["content"]})
        return messages


class SessionStore:
    def __init__(self, directory: Path | str) -> None:
        self.directory = Path(directory).expanduser()
        self.directory.mkdir(parents=True, exist_ok=True)

    def create(self, model: str, workspace: Path | str, provider: str = "") -> Session:
        session_id = new_session_id()
        path = self.directory / f"{session_id}.jsonl"
        session = Session(session_id=session_id, path=path, model=model, workspace=str(workspace))
        session.append(
            "meta", event="session_start", model=model, workspace=str(workspace), provider=provider
        )
        return session

    def open(self, session_id: str, model: str, workspace: Path | str, provider: str = "") -> Session:
        path = self.directory / f"{session_id}.jsonl"
        if not path.exists():
            raise FileNotFoundError(f"session not found: {session_id}")
        session = Session(session_id=session_id, path=path, model=model, workspace=str(workspace))
        session.append("meta", event="session_resume", model=model, provider=provider)
        return session

    def list(self, limit: int = 20) -> List[Session]:
        paths = sorted(self.directory.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)[:limit]
        return [Session(session_id=p.stem, path=p, model="", workspace="") for p in paths]
