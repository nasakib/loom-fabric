"""Registers the Node 2 dashboard as a login autostart entry (Windows only).

Run as a script: ``python -m loom.fabric.node2_startup_script``. Importing this
module must not touch the user's Startup folder.
"""

import os
import sys


def main() -> int:
    appdata = os.environ.get("APPDATA")
    if not appdata:
        print("APPDATA not set; this is a Windows-only helper.")
        return 1

    startup_folder = os.path.join(
        appdata, "Microsoft", "Windows", "Start Menu", "Programs", "Startup"
    )
    vbs_path = os.path.join(startup_folder, "ClothOS_Node2_AutoStart.vbs")
    target_dir = os.environ.get("LOOM_REPO_ROOT") or os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    )
    py_exe = sys.executable

    content = (
        'Set WshShell = CreateObject("WScript.Shell")\r\n'
        f'WshShell.CurrentDirectory = "{target_dir}"\r\n'
        f'WshShell.Run """{py_exe}""" & " -m loom.fabric.dashboard_server", 0, False\r\n'
    )

    with open(vbs_path, "w", encoding="utf-8") as handle:
        handle.write(content)

    print(f"NODE2_STARTUP_ENABLED_SUCCESS: {vbs_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
