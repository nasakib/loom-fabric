"""Configuration for the ClothOS harness.

Precedence (lowest to highest): defaults -> `~/.loom/harness.json` ->
`LOOM_HARNESS_*` environment variables -> explicit CLI flags.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Any, Dict, Optional

CONFIG_PATH = Path.home() / ".loom" / "harness.json"

PERMISSIONS = ("read-only", "workspace-write", "danger-full-access")


@dataclass(frozen=True)
class HarnessConfig:
    """Immutable harness settings."""

    model: str = "qwen2.5:7b"
    base_url: str = "http://127.0.0.1:11434"
    workspace: Path = field(default_factory=Path.cwd)
    permission: str = "workspace-write"
    max_steps: int = 30
    request_timeout_s: int = 180
    command_timeout_s: int = 120
    temperature: float = 0.2
    session_dir: Path = field(default_factory=lambda: Path.home() / ".loom" / "sessions")
    allow_commands: bool = True

    def __post_init__(self) -> None:
        if self.permission not in PERMISSIONS:
            raise ValueError(f"permission must be one of {PERMISSIONS}, got {self.permission!r}")
        if not self.model:
            raise ValueError("model must be non-empty")
        object.__setattr__(self, "workspace", Path(self.workspace).expanduser().resolve())
        object.__setattr__(self, "session_dir", Path(self.session_dir).expanduser())

    def with_overrides(self, **kwargs: Any) -> "HarnessConfig":
        clean = {k: v for k, v in kwargs.items() if v is not None}
        return replace(self, **clean)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["workspace"] = str(self.workspace)
        data["session_dir"] = str(self.session_dir)
        return data


def load_config(path: Optional[Path] = None) -> HarnessConfig:
    """Loads JSON config and applies `LOOM_HARNESS_*` overrides."""
    cfg_path = path or CONFIG_PATH
    values: Dict[str, Any] = {}
    if cfg_path.exists():
        raw = json.loads(cfg_path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError(f"{cfg_path} must contain a JSON object")
        values.update({k: v for k, v in raw.items() if k in HarnessConfig.__dataclass_fields__})

    env_map = {
        "LOOM_HARNESS_MODEL": ("model", str),
        "LOOM_HARNESS_BASE_URL": ("base_url", str),
        "LOOM_HARNESS_WORKSPACE": ("workspace", Path),
        "LOOM_HARNESS_PERMISSION": ("permission", str),
        "LOOM_HARNESS_MAX_STEPS": ("max_steps", int),
        "LOOM_HARNESS_TEMPERATURE": ("temperature", float),
        "LOOM_HARNESS_ALLOW_COMMANDS": ("allow_commands", lambda v: v.lower() in ("1", "true", "yes")),
    }
    for env_name, (field_name, caster) in env_map.items():
        if env_name in os.environ:
            values[field_name] = caster(os.environ[env_name])

    return HarnessConfig(**values)
