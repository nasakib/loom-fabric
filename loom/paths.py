"""Machine-independent locations for repository content and per-user state.

Every path the application writes goes through ``state_dir()``; every path it
reads that ships with the repository goes through ``repo_root()``. Nothing here
assumes a particular user name, drive letter or install directory.
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path
from typing import Optional

from loom.security import loom_home

__all__ = [
    "loom_home",
    "repo_root",
    "repo_path",
    "state_dir",
    "state_path",
    "data_dir",
    "logs_dir",
    "resource",
    "external_tool",
    "python_executable",
]


def repo_root() -> Path:
    """Returns the source checkout root (``LOOM_REPO_ROOT`` overrides it)."""
    override = os.environ.get("LOOM_REPO_ROOT", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    return Path(__file__).resolve().parents[1]


def repo_path(*parts: str) -> Path:
    return repo_root().joinpath(*parts)


def state_dir() -> Path:
    """Per-user writable state directory, created on demand."""
    path = loom_home()
    path.mkdir(parents=True, exist_ok=True)
    return path


def state_path(*parts: str) -> Path:
    return state_dir().joinpath(*parts)


def data_dir() -> Path:
    override = os.environ.get("LOOM_DATA_DIR", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    return repo_path("data")


def logs_dir() -> Path:
    path = state_path("logs")
    path.mkdir(parents=True, exist_ok=True)
    return path


def resource(*parts: str) -> Optional[Path]:
    """Returns the first existing bundled path, or None.

    Looks in the repository first, then next to the installed package so a wheel
    install still finds its bundled assets.
    """
    candidates = [repo_path(*parts), Path(__file__).resolve().parent.joinpath(*parts)]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def external_tool(name: str, env_var: str = "") -> Optional[Path]:
    """Resolves an external executable by env override or PATH lookup."""
    override = os.environ.get(env_var, "").strip() if env_var else ""
    if override:
        candidate = Path(override).expanduser()
        if candidate.exists():
            return candidate
    found = shutil.which(name)
    return Path(found) if found else None


def python_executable() -> str:
    """The interpreter running this process; never a hardcoded install path."""
    return sys.executable
