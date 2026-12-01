"""Minimal, coherent `clothos` CLI.

`clothos` is the small, canonical entrypoint. Legacy pieces are still available
under explicit commands:

- `clothos shell` -> `clothsh` POSIX-ish `ClothOS` shell
- `clothos agent` -> old `ClothOS` `agent_cli`
- `clothos opencode` -> `OpenCode` without starting `ClothOS`/`Loom`
- `clothos unified` -> one-command `ClothOS + Loom + OpenCode`
- `clothos serve` -> `loom.fabric.dashboard_server`
- `clothos start` -> start `ClothOS + Loom + Ollama`
- `clothos status` -> `loom status`
- `clothos recommend` -> `loom recommend`

No `OpenClaw`, `Ray`, `FabricModem`, `Spotlight-Local`, `Moltbook`, `RISC-V`, etc.
are required for minimal `ClothOS`.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

LOOM_ROOT = Path(__file__).resolve().parents[2]

STRIPPED_ENV_VARS = ("PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV")


def _clean_env() -> dict[str, str]:
    import os

    env = os.environ.copy()
    for name in STRIPPED_ENV_VARS:
        env.pop(name, None)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return env


def _python() -> str:
    venv_python = LOOM_ROOT / ".venv" / "Scripts" / "python.exe"
    if venv_python.exists():
        return str(venv_python)
    posix = LOOM_ROOT / ".venv" / "bin" / "python"
    if posix.exists():
        return str(posix)
    return sys.executable


def _loom() -> str:
    venv = LOOM_ROOT / ".venv" / "Scripts" / "loom.exe"
    if venv.exists():
        return str(venv)
    posix = LOOM_ROOT / ".venv" / "bin" / "loom"
    if posix.exists():
        return str(posix)
    found = shutil.which("loom")
    return found or "loom"


def run_module(module: str, args: Sequence[str], *, workspace: Path | None = None) -> int:
    """Runs a `ClothOS`/`loom` Python module in a clean environment."""
    completed = subprocess.run(
        [_python(), "-m", module, *args],
        cwd=str((workspace or Path.cwd()).resolve()),
        env=_clean_env(),
        check=False,
    )
    return completed.returncode


def main() -> int:
    """`clothos` canonical entrypoint."""
    args = sys.argv[1:]

    # No args = streamlined `ClothOS + Loom + OpenCode`, not a 14k-line agent dump.
    if not args:
        from loom.clothos.unified import main as unified_main

        sys.argv = [sys.argv[0]]
        return unified_main()

    cmd, rest = args[0], args[1:]

    if cmd in ("help", "--help", "-h"):
        print(HELP)
        return 0
    if cmd in ("version", "--version", "-v"):
        from loom import __version__

        print(f"ClothOS {__version__} (loom-fabric)")
        return 0

    # Streamlined aliases.
    if cmd == "unified":
        from loom.clothos.unified import main as unified_main

        sys.argv = [sys.argv[0], *rest]
        return unified_main()
    if cmd == "opencode":
        from loom.clothos.opencode_bridge import main as opencode_main

        sys.argv = [sys.argv[0], *rest]
        return opencode_main()
    if cmd == "code":
        from loom.harness.cli import main as harness_main

        sys.argv = [sys.argv[0], *rest]
        harness_main()
        return 0
    if cmd == "agent":
        return run_module("loom.clothos.agent_cli", ["--workspace", str(Path.cwd().resolve()), *rest])
    if cmd == "shell":
        return run_module("loom.clothos.shell", rest)
    if cmd == "serve":
        from uvicorn import run

        run("loom.fabric.dashboard_server:app", host="0.0.0.0", port=8087)
        return 0
    if cmd == "start":
        from loom.clothos.unified import start_clothos_loom

        return start_clothos_loom()
    if cmd == "status":
        completed = subprocess.run([_loom(), "status", *rest], cwd=str(LOOM_ROOT), env=_clean_env(), check=False)
        return completed.returncode
    if cmd == "recommend":
        completed = subprocess.run([_loom(), "recommend", *rest], cwd=str(LOOM_ROOT), env=_clean_env(), check=False)
        return completed.returncode
    if cmd == "probe":
        completed = subprocess.run([_loom(), "probe", *rest], cwd=str(LOOM_ROOT), env=_clean_env(), check=False)
        return completed.returncode

    # Convenience: `clothos "fix this bug"` == `clothos-unified run "fix this bug"`.
    from loom.clothos.unified import main as unified_main

    sys.argv = [sys.argv[0], "run", *args]
    return unified_main()


HELP = """ClothOS minimal CLI

Canonical:
  clothos                         Start ClothOS + Loom + Ollama + OpenCode
  clothos run "fix this bug"      Same, with OpenCode run args
  clothos unified ...             Explicit unified launcher
  clothos opencode ...            OpenCode only
  clothos serve                   ClothOS + Loom :8087
  clothos start                   Start ClothOS + Loom + Ollama
  clothos status                  loom status
  clothos probe                   loom probe
  clothos recommend               loom recommend
  clothos recommend --live        measured Ollama speed

Legacy explicit:
  clothos code [-- args]          Loom harness (loomcode)
  clothos agent                   Old ClothOS agent_cli
  clothos shell                   clothsh / ClothOS shell
  clothos-agent                   clothos-agent.bat equivalent
  clothsh                         legacy ClothOS shell

Other existing tools remain, but are not required:
  ClothOS-Unified.bat
  ClothOS-OpenCode.bat
  clothos-unified
  clothos-opencode
"""


if __name__ == "__main__":
    raise SystemExit(main())
