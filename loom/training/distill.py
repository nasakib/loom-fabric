"""Teacher-to-student distillation dataset generation.

The teacher model (e.g. llama3.3:70b) answers curated prompts; responses are
deduplicated by content hash and written as JSONL with a manifest. This module
does not fine-tune weights - it produces the dataset for llama.cpp/axolotl.
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from loom.harness.provider import OllamaProvider, ProviderError

PROMPTS: List[str] = [
    "Explain in 120 words why measuring before optimizing matters in software engineering.",
    "Write a Python function that splits a list into chunks of size n, with type hints and one edge-case note.",
    "Explain the difference between a process and a thread to a junior developer.",
    "Describe how to debug a failing unit test without guessing: list four concrete steps.",
    "Write a short SQL query that finds the second-highest salary per department, and explain it.",
    "Explain idempotency in HTTP APIs with one example of a violation.",
    "Give a checklist for reviewing a pull request that changes a database schema.",
    "Explain why floating point comparisons need a tolerance, with a one-line example.",
]


@dataclass
class DistillConfig:
    teacher: str = "llama3.3:70b"
    student: str = "loom-sovereign-fast:latest"
    base_url: str = "http://127.0.0.1:11434"
    count: int = 8
    out: Optional[Path] = None
    temperature: float = 0.7
    timeout_s: int = 600


def _normalise(text: str) -> str:
    return " ".join(text.split())


def _fingerprint(prompt: str, response: str) -> str:
    return hashlib.sha256((_normalise(prompt) + "\x00" + _normalise(response)).encode("utf-8")).hexdigest()


def _existing_hashes(path: Path) -> set[str]:
    hashes: set[str] = set()
    if not path.exists():
        return hashes
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict) and row.get("sha256"):
            hashes.add(row["sha256"])
    return hashes


def distill(
    config: DistillConfig,
    *,
    chat_fn: Optional[Callable[[str], str]] = None,
) -> Dict[str, Any]:
    """Generates deduplicated distillation rows and returns a summary."""
    if config.count <= 0:
        raise ValueError("count must be positive")

    out = Path(config.out) if config.out else Path("data") / "training" / f"distill-{datetime.now(timezone.utc):%Y%m%d-%H%M%S}.jsonl"
    out = out.expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)

    if chat_fn is None:
        provider = OllamaProvider(base_url=config.base_url, model=config.teacher, timeout_s=config.timeout_s,
                                  temperature=config.temperature)

        def chat_fn(prompt: str) -> str:  # type: ignore[misc]
            message = provider.chat([{"role": "user", "content": prompt}])
            return message.get("content", "")

    seen = _existing_hashes(out)
    written = 0
    skipped = 0
    errors = 0
    rows: List[Dict[str, Any]] = []

    for index in range(config.count):
        prompt = PROMPTS[index % len(PROMPTS)]
        try:
            response = chat_fn(prompt)
        except (ProviderError, OSError) as exc:
            errors += 1
            if written == 0 and errors >= 3:
                raise ProviderError(f"teacher {config.teacher!r} failed repeatedly: {exc}") from exc
            continue
        response = (response or "").strip()
        if not response:
            skipped += 1
            continue
        digest = _fingerprint(prompt, response)
        if digest in seen:
            skipped += 1
            continue
        seen.add(digest)
        row = {
            "id": f"{config.student.split(':')[0]}-{digest[:12]}",
            "prompt": prompt,
            "response": response,
            "teacher": config.teacher,
            "student": config.student,
            "sha256": digest,
            "created": round(time.time(), 3),
        }
        rows.append(row)
        written += 1

    if rows:
        with out.open("a", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    manifest = {
        "out": str(out),
        "teacher": config.teacher,
        "student": config.student,
        "written": written,
        "skipped_duplicates": skipped,
        "errors": errors,
        "created": datetime.now(timezone.utc).isoformat(),
        "note": "Dataset for external fine-tuning; no weights were modified.",
    }
    out.with_suffix(out.suffix + ".manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest
