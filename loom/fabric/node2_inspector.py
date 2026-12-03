"""Local hardware and process diagnostics for a fabric node.

Portable through psutil and the hardware profiler. Windows-only startup and
scheduled-task inspection uses explicit PowerShell argv, never ``shell=True``.
"""

from __future__ import annotations

import os
import platform
import subprocess

import psutil

from loom.platform_compat import no_window_kwargs, shell_argv
from loom.stitch.profiler import HardwareProfiler


def run_diagnostics() -> None:
    print("=" * 66)
    print("FABRIC NODE SYSTEM, HARDWARE & DRIVER DIAGNOSTICS")
    print(f"Platform: {platform.platform()} | Python: {platform.python_version()}")
    print("=" * 66)

    print("\n--- GPU & DRIVER STATUS ---")
    try:
        profile = HardwareProfiler().build_node_profile()
        for gpu in profile.gpus:
            print(gpu)
        if not profile.gpus:
            print("No supported GPU detected; running on CPU.")
    except Exception as exc:
        print(f"GPU probe failed: {exc}")

    print("\n--- CPU & MEMORY ---")
    memory = psutil.virtual_memory()
    print(f"Logical CPUs: {psutil.cpu_count()} | Physical CPUs: {psutil.cpu_count(logical=False)}")
    print(f"RAM total: {memory.total / 1024**3:.1f} GiB | available: {memory.available / 1024**3:.1f} GiB")

    if os.name == "nt":
        print("\n--- STARTUP ENTRIES & SCHEDULED TASKS ---")
        script = (
            "Get-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Run' "
            "-ErrorAction SilentlyContinue | Format-List; "
            "Get-ChildItem \"$env:APPDATA\\Microsoft\\Windows\\Start Menu\\Programs\\Startup\" "
            "-ErrorAction SilentlyContinue | Select-Object Name, FullName | Format-List; "
            "Get-ScheduledTask -ErrorAction SilentlyContinue | "
            "Where-Object { $_.TaskName -match 'Loom|ClothOS' } | "
            "Select-Object TaskName, State | Format-Table -AutoSize"
        )
        try:
            result = subprocess.run(
                shell_argv(script), capture_output=True, text=True, timeout=15, **no_window_kwargs()
            )
            print(result.stdout.strip() or "No Loom startup entries found.")
        except Exception as exc:
            print(f"Startup inspection failed: {exc}")

    print("\n--- ACTIVE SHELL / PYTHON PROCESSES ---")
    for process in psutil.process_iter(["pid", "ppid", "name", "cmdline"]):
        try:
            name = (process.info["name"] or "").lower()
            if any(part in name for part in ("python", "powershell", "pwsh", "cmd", "conhost")):
                command = " ".join(process.info.get("cmdline") or [])
                print(f"{process.info['pid']:>6} {process.info['ppid']:>6} {name}: {command[:160]}")
        except (psutil.Error, OSError):
            continue


if __name__ == "__main__":
    run_diagnostics()
