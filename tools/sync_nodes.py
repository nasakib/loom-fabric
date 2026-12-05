"""Builds and deploys a source bundle from Node 1 to Node 2.

Node 1 serves the bundle at /api/cluster/sync_bundle.zip; Node 2's
/api/os/shell/exec endpoint (host PowerShell fallback) downloads and unpacks it.

Excluded: virtualenvs, git data, caches, runtime state (data/, deliverables/,
databases, logs, media) and secrets.

Usage:
    python tools/sync_nodes.py --build
    python tools/sync_nodes.py --deploy
    python tools/sync_nodes.py --verify
    python tools/sync_nodes.py --build --deploy --verify
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.request
from pathlib import Path

from loom.security import get_master_token

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "loom" / "fabric" / "sync_bundle.zip"
NODE1_URL = "http://192.168.99.1:8087"
NODE2_URL = "http://192.168.99.2:8087"
NODE2_REPO = r"C:\Users\natsa\Documents\loom-fabric"

INCLUDE_DIRS = ("loom", "fabric", "tests", "docs", "scripts", "tools", "config", "guis", "bin", "integrations")
ROOT_GLOBS = ("*.py", "*.toml", "*.md", "*.bat", "*.cmd", "*.ps1", "*.json", "*.yml", "*.yaml", "*.txt")
EXCLUDE_DIRS = {
    ".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache", ".ruff_cache",
    "data", "deliverables", "artifacts", "exports", "interpretations", "traces", "vault",
    "sovereign_vault", "clothos_root", "logs", "test_term_sub", ".clothos_sandbox",
    ".loom_enclave", "target", "dist", "build", ".mypy_cache",
}
EXCLUDE_SUFFIXES = {
    ".db", ".db-wal", ".db-shm", ".log", ".zip", ".img", ".iso", ".gguf", ".onnx",
    ".wav", ".mp4", ".gif", ".png", ".jpg", ".jpeg", ".webp", ".pdf", ".pyc",
}
MAX_FILE_BYTES = 2_000_000


def iter_source_files():
    root_resolved = ROOT.resolve()
    for dirname in INCLUDE_DIRS:
        base = ROOT / dirname
        if not base.is_dir():
            continue
        for current, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS and not d.startswith(".loom")]
            for name in files:
                path = Path(current) / name
                if path.is_symlink() or name.startswith("."):
                    continue
                if path.suffix.lower() in EXCLUDE_SUFFIXES or path.name in EXCLUDE_SUFFIXES:
                    continue
                try:
                    if path.stat().st_size > MAX_FILE_BYTES:
                        continue
                except OSError:
                    continue
                yield path, path.relative_to(root_resolved)
    for name in os.listdir(ROOT):
        path = ROOT / name
        if not path.is_file() or name.startswith("."):
            continue
        if any(path.match(pattern) for pattern in ROOT_GLOBS) and path.suffix.lower() not in EXCLUDE_SUFFIXES:
            yield path, path.relative_to(root_resolved)


def build_bundle() -> dict:
    import zipfile

    files = sorted(iter_source_files(), key=lambda item: str(item[1]))
    BUNDLE.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(BUNDLE, "w", zipfile.ZIP_DEFLATED) as archive:
        for path, rel in files:
            archive.write(path, rel.as_posix())
    data = BUNDLE.read_bytes()
    summary = {
        "bundle": str(BUNDLE),
        "files": len(files),
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }
    print(json.dumps(summary, indent=2))
    return summary


def node2_exec(command: str, timeout: int = 180) -> dict:
    token = get_master_token()
    if not token:
        raise RuntimeError("no fabric token configured; cannot authenticate to Node 2")
    payload = json.dumps({"command": command}).encode("utf-8")
    request = urllib.request.Request(
        f"{NODE2_URL}/api/os/shell/exec",
        data=payload,
        headers={"Content-Type": "application/json", "X-Fabric-Token": token},
        method="POST",
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def deploy() -> dict:
    if not BUNDLE.exists():
        build_bundle()
    token = get_master_token()
    if not token:
        raise RuntimeError("no fabric token configured; cannot download bundle from Node 1")
    download = (
        "$ProgressPreference='SilentlyContinue'; "
        f"$dst='{NODE2_REPO}'; $zip=Join-Path $dst 'sync_bundle.zip'; "
        f"$hdr=@{{'X-Fabric-Token'='{token}'}}; "
        f"Invoke-WebRequest -UseBasicParsing '{NODE1_URL}/api/cluster/sync_bundle.zip' -Headers $hdr -OutFile $zip -TimeoutSec 120; "
        "Write-Output ('DOWNLOADED=' + (Get-Item $zip).Length)"
    )
    result = node2_exec(download, timeout=120)
    print(json.dumps(result, indent=2))
    extract_code = (
        "import zipfile; "
        f"zipfile.ZipFile(r'{NODE2_REPO}\\sync_bundle.zip').extractall(r'{NODE2_REPO}'); "
        "print('SYNC_EXTRACTED')"
    )
    extract = (
        f"& '{NODE2_REPO}\\.venv\\Scripts\\python.exe' -c \"{extract_code}\"; "
        f"Remove-Item '{NODE2_REPO}\\sync_bundle.zip' -Force"
    )
    extract_result = node2_exec(extract, timeout=180)
    print(json.dumps(extract_result, indent=2))
    cleanup = (
        f"Remove-Item '{NODE2_REPO}\\platforms\\clothos-x86','{NODE2_REPO}\\platforms\\clothos-riscv' "
        "-Recurse -Force -ErrorAction SilentlyContinue; "
        f"Remove-Item '{NODE2_REPO}\\loom\\virtual_device\\torch_shim.py' -Force -ErrorAction SilentlyContinue; "
        "Write-Output 'CLEANED'"
    )
    cleanup_result = node2_exec(cleanup, timeout=120)
    print(json.dumps(cleanup_result, indent=2))
    return {"download": result, "extract": extract_result, "cleanup": cleanup_result}


def verify() -> dict:
    check = (
        "$ErrorActionPreference='Stop'; "
        f"$dst='{NODE2_REPO}'; "
        "$env:PYTHONPATH=$dst; "
        "Set-Location $dst; "
        "Write-Output ('HARNESS=' + (Test-Path (Join-Path $dst 'loom\\harness\\agent.py'))); "
        "Write-Output ('DOCS=' + (Test-Path (Join-Path $dst 'docs\\HARNESS.md'))); "
        "Write-Output ('PRUNE=' + (Test-Path (Join-Path $dst 'tools\\prune_state.py'))); "
        "& (Join-Path $dst '.venv\\Scripts\\python.exe') -c \"import loom.harness.agent, loom.gen.image, loom.training.distill; print('IMPORT_OK')\""
    )
    result = node2_exec(check, timeout=180)
    print(json.dumps(result, indent=2))
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true", help="pack the source bundle")
    parser.add_argument("--deploy", action="store_true", help="send it to Node 2 and extract")
    parser.add_argument("--verify", action="store_true", help="check Node 2 imports the new modules")
    args = parser.parse_args(argv)
    if not (args.build or args.deploy or args.verify):
        parser.print_help()
        return 2
    if args.build:
        build_bundle()
    if args.deploy:
        deploy()
    if args.verify:
        result = verify()
        if result.get("exit_code") != 0 or "IMPORT_OK" not in (result.get("stdout") or ""):
            print("verification failed", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
