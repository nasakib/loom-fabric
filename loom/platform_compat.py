"""Small OS-compatibility helpers for the portable core.

Keep platform-specific imports and flags here instead of spreading them through
callers. Functions fail with an actionable error on unsupported platforms.
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
import webbrowser
from typing import Any, Dict, List, Optional, Sequence


def is_windows() -> bool:
    return os.name == "nt"


def no_window_kwargs() -> Dict[str, Any]:
    """Process flags that prevent a console window on Windows; no-op elsewhere."""
    if not is_windows():
        return {}
    return {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)}


def open_url(url: str) -> bool:
    """Open a URL in the user's browser, returning whether a handler was found."""
    return bool(webbrowser.open(url))


def shell_argv(command: str) -> List[str]:
    """Return a safe shell invocation for an explicit command string."""
    if is_windows():
        shell = shutil.which("pwsh") or shutil.which("powershell")
        if not shell:
            raise RuntimeError("PowerShell is required on Windows")
        return [shell, "-NoProfile", "-NonInteractive", "-Command", command]
    shell = shutil.which("sh") or "/bin/sh"
    return [shell, "-c", command]


def run_shell(
    command: str,
    *,
    timeout: float = 30.0,
    cwd: Optional[str] = None,
    check: bool = False,
) -> subprocess.CompletedProcess:
    """Run an explicit command through the native shell without shell=True."""
    return subprocess.run(
        shell_argv(command),
        cwd=cwd,
        timeout=timeout,
        check=check,
        capture_output=True,
        text=True,
        **no_window_kwargs(),
    )


def kill_tree(pid: int, *, force: bool = False, timeout: float = 5.0) -> List[int]:
    """Terminate a process and its children; return the PIDs signalled."""
    import psutil

    process = psutil.Process(pid)
    children = process.children(recursive=True)
    targets = children + [process]
    for item in targets:
        try:
            item.kill() if force else item.terminate()
        except psutil.Error:
            continue
    _, alive = psutil.wait_procs(targets, timeout=timeout)
    for item in alive:
        try:
            item.kill()
        except psutil.Error:
            pass
    return [item.pid for item in targets]


def service_kind() -> str:
    """Return the native service manager name for the current platform."""
    system = platform.system().lower()
    if system == "windows":
        return "task-scheduler"
    if system == "darwin":
        return "launchd"
    if system == "linux":
        return "systemd"
    return "unsupported"


def detached_kwargs() -> Dict[str, Any]:
    """Kwargs for launching a background service detached from the caller."""
    if is_windows():
        return no_window_kwargs()
    return {"start_new_session": True}
