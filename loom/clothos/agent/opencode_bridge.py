"""ClothOS bridge to the OpenCode coding-agent harness.

This intentionally keeps OpenCode itself unmodified.  ClothOS supplies the
workspace, `AGENTS.md`, and `opencode.jsonc`; OpenCode supplies the coding-agent
CLI, session model, tool loop, provider selection, and service management.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

LOOM_ROOT = Path(__file__).resolve().parents[2]

# Python environments used by loom-fabric and OpenCode must not leak into each other.
STRIPPED_ENV_VARS = ("PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV")


def _opencode_executable() -> str:
    """Finds OpenCode, including Windows PowerShell npm shims."""
    for name in ("opencode", "opencode.cmd", "opencode.exe", "opencode.ps1"):
        found = shutil.which(name)
        if found:
            return found
    raise SystemExit(
        "OpenCode executable not found. Install OpenCode and ensure `opencode` is on PATH. "
        "ClothOS itself does not require OpenCode unless you use `clothos-opencode`."
    )


def _subprocess_argv(executable: str, args: Sequence[str]) -> list[str]:
    """Builds argv, invoking .ps1 shims through PowerShell on Windows."""
    if os.name == "nt" and executable.lower().endswith(".ps1"):
        return [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            executable,
            *args,
        ]
    return [executable, *args]


def run_opencode(args: Sequence[str], *, workspace: Path | None = None) -> int:
    """Runs OpenCode in a clean cross-environment Python workspace."""
    executable = _opencode_executable()
    cwd = (workspace or Path.cwd()).resolve()

    env = os.environ.copy()
    for name in STRIPPED_ENV_VARS:
        env.pop(name, None)
    env["PYTHONIOENCODING"] = "utf-8"
    env.setdefault("PYTHONUTF8", "1")

    # Do not inject loom-fabric's Python package path into OpenCode's server.
    # ClothOS reads AGENTS.md / opencode.jsonc from cwd; model providers are separate.
    completed = subprocess.run(
        _subprocess_argv(executable, list(args)),
        cwd=str(cwd),
        env=env,
        check=False,
    )
    return completed.returncode


def main() -> int:
    """CLI entrypoint for `clothos-opencode`."""
    args = sys.argv[1:]

    # ClothOS convenience defaults: make bare `clothos-opencode "fix..."` behave like OpenCode run.
    # Preserve explicit OpenCode subcommands such as `opencode run`, `opencode serve`, `opencode models`, etc.
    if not args:
        return run_opencode([])
    if args[0].startswith("-"):
        return run_opencode(["run", *args])
    known_opencode_subcommands = {
        "run",
        "serve",
        "web",
        "models",
        "service",
        "api",
        "mcp",
        "agent",
        "command",
        "skill",
        "plugin",
        "provider",
        "auth",
        "completion",
        "help",
        "version",
    }
    if args[0] not in known_opencode_subcommands:
        return run_opencode(["run", *args])
    return run_opencode(args)


if __name__ == "__main__":
    raise SystemExit(main())
