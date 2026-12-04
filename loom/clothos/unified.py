"""One-command streamlined ClothOS + Loom + OpenCode launcher."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from loom.clothos.opencode_bridge import run_opencode

LOOM_ROOT = Path(__file__).resolve().parents[2]
START_CLOTHOS_LOOM = LOOM_ROOT / "scripts" / "windows" / "Start-ClothOS-System.ps1"

# Keep ClothOS/Loom Python and OpenCode Python environments independent.
STRIPPED_ENV_VARS = ("PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV")


def _clean_env() -> dict[str, str]:
    env = os.environ.copy()
    for name in STRIPPED_ENV_VARS:
        env.pop(name, None)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return env


def start_clothos_loom() -> int:
    """Starts ClothOS + Loom + Ollama using the existing canonical starter."""
    if os.name == "nt":
        powershell = shutil.which("powershell") or shutil.which("pwsh") or "powershell"
        completed = subprocess.run(
            [
                powershell,
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(START_CLOTHOS_LOOM),
            ],
            cwd=str(LOOM_ROOT),
            env=_clean_env(),
            check=False,
        )
        return completed.returncode

    # Non-Windows fallback: run `loom serve` in background if nothing is already serving.
    # The canonical Windows path is Start-ClothOS-System.ps1; this keeps clothos-unified usable elsewhere.
    venv_loom = LOOM_ROOT / ".venv" / "bin" / "loom"
    loom = str(venv_loom) if venv_loom.exists() else (shutil.which("loom") or "loom")
    log_path = LOOM_ROOT / "clothos_system.log"
    err_path = LOOM_ROOT / "clothos_system.err.log"
    with log_path.open("ab") as out, err_path.open("ab") as err:
        proc = subprocess.Popen(
            [loom, "serve", "--host", "0.0.0.0", "--port", "8087"],
            cwd=str(LOOM_ROOT),
            env=_clean_env(),
            stdout=out,
            stderr=err,
        )
    # Do not require the caller to manage this child; ClothOS-Unified intentionally owns startup.
    print(f"ClothOS + Loom starting on http://127.0.0.1:8087/ (pid {proc.pid})")
    return 0


def main() -> int:
    """Starts ClothOS + Loom + Ollama, then opens OpenCode in the same workspace."""
    workspace = Path.cwd().resolve()
    args = sys.argv[1:]

    # `clothos-unified serve` is not an OpenCode passthrough; one command always starts ClothOS + Loom.
    start_status = start_clothos_loom()
    if start_status != 0:
        return start_status

    return run_opencode(args, workspace=workspace)


if __name__ == "__main__":
    raise SystemExit(main())
