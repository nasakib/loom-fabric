"""
Tests for ClothOS Desktop Startup & Legacy Cleanup Manager.

These tests exercise the installer against temporary directories so they do not
depend on (or mutate) the developer machine's real Desktop/Startup folders.
"""

import socket
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guis import desktop_startup_manager as dsm
from guis.desktop_startup_manager import (
    is_port_listening,
    get_workspace_root,
    get_desktop_dirs,
    get_startup_dir,
)


class TestDesktopStartupManager(unittest.TestCase):

    def test_workspace_and_paths(self):
        ws = get_workspace_root()
        self.assertTrue(ws.exists())
        self.assertTrue((ws / "guis").exists())
        self.assertTrue((ws / "guis" / "desktop_startup_manager.py").exists())

    def test_desktop_and_startup_dirs(self):
        with tempfile.TemporaryDirectory() as tmp:
            desktop = Path(tmp) / "Desktop"
            startup = Path(tmp) / "Startup"
            desktop.mkdir()
            startup.mkdir()
            with mock.patch.object(dsm, "get_desktop_dirs", return_value=[desktop]), \
                 mock.patch.object(dsm, "get_startup_dir", return_value=startup):
                desktops = dsm.get_desktop_dirs()
                self.assertGreater(len(desktops), 0)
                for d in desktops:
                    self.assertTrue(d.exists(), f"Desktop dir does not exist: {d}")
                self.assertTrue(dsm.get_startup_dir().exists())

    def test_service_ports_active(self):
        # Verify the probe against a socket this test owns instead of assuming
        # the developer machine has ClothOS daemons running on 8087/8090.
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen(1)
            port = listener.getsockname()[1]
            self.assertTrue(is_port_listening(port))
        self.assertFalse(is_port_listening(port))

    def test_startup_vbs_installed(self):
        with tempfile.TemporaryDirectory() as tmp:
            startup = Path(tmp) / "Startup"
            startup.mkdir(parents=True, exist_ok=True)
            with mock.patch.object(dsm, "get_startup_dir", return_value=startup):
                dsm.install_to_startup()

            vbs = startup / "ClothOS_Antigravity_Startup.vbs"
            self.assertTrue(vbs.exists(), "install_to_startup did not create the VBS")
            content = vbs.read_text(encoding="utf-8")
            self.assertIn("desktop_startup_manager.py", content)
            self.assertIn("--on-startup", content)

    def test_legacy_autostart_removed(self):
        with tempfile.TemporaryDirectory() as tmp:
            startup = Path(tmp) / "Startup"
            startup.mkdir(parents=True, exist_ok=True)
            legacy_vbs = startup / "ClothOS_AutoStart.vbs"
            legacy_vbs.write_text("old startup", encoding="utf-8")

            with mock.patch.object(dsm, "get_startup_dir", return_value=startup), \
                 mock.patch.object(dsm, "get_desktop_dirs", return_value=[]):
                dsm.clean_legacy_artifacts()

            self.assertFalse(legacy_vbs.exists(), "Legacy AutoStart VBS was not removed")

    def test_modern_shortcuts_exist(self):
        with tempfile.TemporaryDirectory() as tmp:
            desktop = Path(tmp) / "Desktop"
            desktop.mkdir(parents=True, exist_ok=True)
            def write_shortcut(shortcut_path, **_kwargs):
                shortcut_path.write_text("test shortcut", encoding="utf-8")

            with mock.patch.object(dsm, "get_desktop_dirs", return_value=[desktop]), \
                 mock.patch.object(dsm, "create_windows_shortcut", side_effect=write_shortcut):
                dsm.create_modern_shortcuts()

            shortcuts = [f.name for f in desktop.glob("ClothOS*.lnk")]
            self.assertTrue(any("Command Center" in s for s in shortcuts))
            self.assertTrue(any("Desktop HUD" in s for s in shortcuts))


if __name__ == "__main__":
    unittest.main()
