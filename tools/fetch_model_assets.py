#!/usr/bin/env python3
"""Provision the sovereign runtime model assets (GGUF weights + ONNX embeddings).

These files are large runtime assets, not repository content.  They are
downloaded into the gitignored ``loom/clothos_root/{models,embeddings}`` tree.
The downloader is resumable and verifies the final byte count before moving a
``.part`` file into place.

Usage::

    python tools/fetch_model_assets.py
    python tools/fetch_model_assets.py --check
"""
from __future__ import annotations

import argparse
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = ROOT / "loom" / "clothos_root" / "models"
EMBEDDINGS_DIR = ROOT / "loom" / "clothos_root" / "embeddings"

# (filename, url, expected bytes, destination directory)
ASSETS = (
    (
        "all-MiniLM-L6-v2.onnx",
        "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/main/onnx/model.onnx",
        90_405_214,
        EMBEDDINGS_DIR,
    ),
    (
        "vocab.txt",
        "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/main/vocab.txt",
        231_508,
        EMBEDDINGS_DIR,
    ),
    (
        "qwen2.5-coder-7b-instruct-q4_k_m.gguf",
        "https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct-GGUF/resolve/main/qwen2.5-coder-7b-instruct-q4_k_m.gguf",
        4_683_073_536,
        MODELS_DIR,
    ),
    (
        "deepseek-r1-distill-qwen-7b-q4_k_m.gguf",
        "https://huggingface.co/bartowski/DeepSeek-R1-Distill-Qwen-7B-GGUF/resolve/main/DeepSeek-R1-Distill-Qwen-7B-Q4_K_M.gguf",
        4_683_073_504,
        MODELS_DIR,
    ),
    (
        "qwen2.5-3b-instruct-q4_k_m.gguf",
        "https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/resolve/main/qwen2.5-3b-instruct-q4_k_m.gguf",
        2_104_932_768,
        MODELS_DIR,
    ),
)


def _download(url: str, dest: Path, expected: int) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size == expected:
        print(f"[skip] {dest.name} ({expected:,} bytes)", flush=True)
        return
    if dest.exists():
        print(f"[replace] {dest.name}: {dest.stat().st_size:,} bytes (expected {expected:,})", flush=True)
        dest.unlink()

    part = dest.with_name(dest.name + ".part")
    for attempt in range(1, 4):
        offset = part.stat().st_size if part.exists() else 0
        request = urllib.request.Request(url, headers={"User-Agent": "loom-fabric-fetch/1.0"})
        if offset:
            request.add_header("Range", f"bytes={offset}-")
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                if offset and response.status != 206:
                    print(f"[restart] {dest.name}: server ignored range request", flush=True)
                    offset = 0
                mode = "ab" if offset else "wb"
                with open(part, mode) as handle:
                    written = offset
                    last_report = time.time()
                    while True:
                        chunk = response.read(4 * 1024 * 1024)
                        if not chunk:
                            break
                        handle.write(chunk)
                        written += len(chunk)
                        if time.time() - last_report >= 15:
                            pct = written / expected * 100 if expected else 0
                            print(f"  {dest.name}: {written / 1e9:.2f}/{expected / 1e9:.2f} GB ({pct:.1f}%)", flush=True)
                            last_report = time.time()
        except Exception as exc:  # noqa: BLE001 - retry on any transport error
            print(f"[retry {attempt}] {dest.name}: {exc}", flush=True)
            time.sleep(2)
            continue

        actual = part.stat().st_size
        if actual == expected:
            part.replace(dest)
            print(f"[ok] {dest.name} ({actual:,} bytes)", flush=True)
            return
        print(f"[retry {attempt}] {dest.name}: got {actual:,}, expected {expected:,}", flush=True)
        time.sleep(1)

    raise SystemExit(f"Failed to download {dest.name} after 3 attempts")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Only report which assets are present")
    args = parser.parse_args()

    missing = 0
    for filename, url, expected, directory in ASSETS:
        dest = directory / filename
        present = dest.exists() and dest.stat().st_size == expected
        print(f"[{ 'ok' if present else 'missing' }] {dest}")
        if not present:
            missing += 1
            if not args.check:
                _download(url, dest, expected)

    if missing and args.check:
        print(f"{missing} asset(s) missing; run without --check to download.")
        return 1
    print("All model assets present.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
