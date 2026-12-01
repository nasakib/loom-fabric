"""Prepare Loom fine-tuning datasets and training configs.

This module does not train weights. It turns the project's JSONL datasets into
deduplicated chat-format train/validation splits plus ready-to-run Axolotl,
llama.cpp, and Ollama Modelfile artifacts. Actual training runs on a GPU box
with one of those toolchains installed.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

DEFAULT_DATASETS = [
    "data/training/*.jsonl",
    "loom/data/training/*.jsonl",
]

SYSTEM_DEFAULT = (
    "You are Loom, the ClothOS/Loom Fabric coding and reasoning model. "
    "Be precise, verify claims, and prefer concrete steps over speculation."
)


@dataclass
class PrepareResult:
    out_dir: Path
    train_count: int
    val_count: int
    skipped: int
    duplicates: int
    manifest: Path


def _canonical(messages: List[Dict[str, str]]) -> str:
    return json.dumps(messages, sort_keys=True, ensure_ascii=False)


def normalize_record(row: Dict[str, Any]) -> Optional[List[Dict[str, str]]]:
    """Accepts the dataset shapes used in this repo and returns chat messages."""
    if not isinstance(row, dict):
        return None

    if isinstance(row.get("messages"), list):
        messages: List[Dict[str, str]] = []
        for message in row["messages"]:
            if not isinstance(message, dict):
                return None
            role = str(message.get("role", "")).strip()
            content = message.get("content")
            if role not in ("system", "user", "assistant") or not isinstance(content, str) or not content.strip():
                return None
            messages.append({"role": role, "content": content.strip()})
        return messages or None

    system = row.get("system_prompt") or row.get("system")
    user = row.get("user_prompt") or row.get("prompt") or row.get("instruction") or row.get("question")
    assistant = (
        row.get("teacher_response")
        or row.get("response")
        or row.get("output")
        or row.get("answer")
        or row.get("assistant")
    )
    if not isinstance(user, str) or not user.strip():
        return None
    if not isinstance(assistant, str) or not assistant.strip():
        return None

    messages = []
    if isinstance(system, str) and system.strip():
        messages.append({"role": "system", "content": system.strip()})
    messages.append({"role": "user", "content": user.strip()})
    messages.append({"role": "assistant", "content": assistant.strip()})
    return messages


def iter_datasets(patterns: Sequence[str], root: Path) -> Iterable[Path]:
    seen = set()
    for pattern in patterns:
        for path in sorted(root.glob(pattern)):
            if path.is_file() and path not in seen:
                seen.add(path)
                yield path


def prepare(
    patterns: Sequence[str] = DEFAULT_DATASETS,
    *,
    root: Path | str = Path("."),
    out_dir: Optional[Path | str] = None,
    val_ratio: float = 0.05,
    base_model: str = "loom-sovereign-fast:latest",
    apply: bool = False,
) -> PrepareResult:
    root = Path(root).resolve()
    val_ratio = max(0.0, min(0.5, float(val_ratio)))
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    target_dir = Path(out_dir) if out_dir else root / "data" / "training" / "prepared" / stamp
    target_dir = target_dir.resolve()

    samples: Dict[str, List[Dict[str, str]]] = {}
    skipped = 0
    duplicates = 0
    sources: List[Dict[str, Any]] = []

    for path in iter_datasets(patterns, root):
        count = 0
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                skipped += 1
                continue
            messages = normalize_record(row)
            if messages is None:
                skipped += 1
                continue
            digest = hashlib.sha256(_canonical(messages).encode("utf-8")).hexdigest()
            if digest in samples:
                duplicates += 1
                continue
            samples[digest] = messages
            count += 1
        sources.append({"path": str(path.relative_to(root)), "accepted": count})

    train_rows: List[Dict[str, Any]] = []
    val_rows: List[Dict[str, Any]] = []
    for digest, messages in samples.items():
        row = {"messages": messages, "sha256": digest}
        bucket = int(digest[:8], 16) / 0xFFFFFFFF
        (val_rows if bucket < val_ratio else train_rows).append(row)

    result = PrepareResult(
        out_dir=target_dir,
        train_count=len(train_rows),
        val_count=len(val_rows),
        skipped=skipped,
        duplicates=duplicates,
        manifest=target_dir / "manifest.json",
    )
    if not apply:
        return result

    target_dir.mkdir(parents=True, exist_ok=True)
    _write_jsonl(target_dir / "train.jsonl", train_rows)
    _write_jsonl(target_dir / "val.jsonl", val_rows)
    (target_dir / "axolotl.yaml").write_text(_axolotl_yaml(base_model, target_dir), encoding="utf-8")
    (target_dir / "Modelfile").write_text(_modelfile(base_model), encoding="utf-8")
    (target_dir / "train-llamacpp.ps1").write_text(_llamacpp_script(target_dir), encoding="utf-8")
    manifest = {
        "created": datetime.now(timezone.utc).isoformat(),
        "base_model": base_model,
        "datasets": sources,
        "train": len(train_rows),
        "val": len(val_rows),
        "skipped": skipped,
        "duplicates": duplicates,
        "train_sha256": _file_hash(target_dir / "train.jsonl"),
        "val_sha256": _file_hash(target_dir / "val.jsonl"),
    }
    result.manifest.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return result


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


def _axolotl_yaml(base_model: str, directory: Path) -> str:
    return (
        f"base_model: {base_model}\n"
        "load_in_4bit: true\n"
        "adapter: lora\n"
        "lora_r: 16\n"
        "lora_alpha: 32\n"
        "lora_dropout: 0.05\n"
        "micro_batch_size: 1\n"
        "gradient_accumulation_steps: 8\n"
        "num_epochs: 2\n"
        "learning_rate: 0.0002\n"
        "cutoff_len: 4096\n"
        "dataset_prepared_path: ./prepared\n"
        "output_dir: ./lora-out\n"
        "datasets:\n"
        f"  - path: {directory / 'train.jsonl'}\n"
        "    type: chat_template\n"
        f"val_set_size: 0\n"
        "val_dataset:\n"
        f"  - path: {directory / 'val.jsonl'}\n"
        "    type: chat_template\n"
    )


def _modelfile(base_model: str) -> str:
    return (
        f"FROM {base_model}\n"
        f'SYSTEM """{SYSTEM_DEFAULT}"""\n'
        "PARAMETER temperature 0.6\n"
        "PARAMETER top_p 0.9\n"
    )


def _llamacpp_script(directory: Path) -> str:
    return (
        "# Requires a llama.cpp build with finetune support and a GGUF model.\n"
        "# Convert chat JSONL to plain text first; llama.cpp finetune expects text.\n"
        "$ErrorActionPreference = 'Stop'\n"
        f"$dir = '{directory}'\n"
        "llama-finetune --model-base base.gguf --train-data (Join-Path $dir 'train.txt') "
        "--lora-out (Join-Path $dir 'lora.gguf') --threads 8 --ctx 4096\n"
    )
