"""Configuration for the ClothOS harness.

Precedence (lowest to highest): defaults -> ~/.loom/harness.json ->
LOOM_HARNESS_* environment variables -> explicit CLI flags.

Providers are a named registry: each entry describes how to reach a backend
(local Ollama or any OpenAI-compatible endpoint) plus its default model and
where its key lives. The active provider is selected by name.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Any, Dict, Mapping, Optional

CONFIG_PATH = Path.home() / ".loom" / "harness.json"

PERMISSIONS = ("read-only", "workspace-write", "danger-full-access")

PROVIDER_TYPES = ("ollama", "openai")

OLLAMA_DEFAULT_MODEL = "qwen2.5:7b"
OPENROUTER_DEFAULT_MODEL = "qwen/qwen3-coder-30b-a3b-instruct"


@dataclass(frozen=True)
class ProviderSpec:
    """One named backend: transport, endpoint, default model, and key source."""

    type: str = "openai"
    base_url: str = ""
    model: str = ""
    key_env: str = ""
    key_file: Optional[Path] = None
    referer: str = ""
    title: str = ""

    def __post_init__(self) -> None:
        if self.type not in PROVIDER_TYPES:
            raise ValueError(f"provider type must be one of {PROVIDER_TYPES}, got {self.type!r}")
        if self.key_file is not None:
            object.__setattr__(self, "key_file", Path(self.key_file).expanduser())

    def to_dict(self) -> Dict[str, Any]:
        data: Dict[str, Any] = {"type": self.type, "model": self.model}
        if self.base_url:
            data["base_url"] = self.base_url
        if self.key_env:
            data["key_env"] = self.key_env
        if self.key_file is not None:
            data["key_file"] = str(self.key_file)
        if self.referer:
            data["referer"] = self.referer
        if self.title:
            data["title"] = self.title
        return data


def _builtin_providers() -> Dict[str, ProviderSpec]:
    return {
        "ollama": ProviderSpec(
            type="ollama",
            base_url="http://127.0.0.1:11434",
            model=OLLAMA_DEFAULT_MODEL,
        ),
        "openrouter": ProviderSpec(
            type="openai",
            base_url="https://openrouter.ai/api/v1",
            model=OPENROUTER_DEFAULT_MODEL,
            key_env="OPENROUTER_API_KEY",
            key_file=Path.home() / ".loom" / "openrouter.key",
            referer="https://github.com/loom-fabric",
            title="LoomCode",
        ),
    }


def parse_providers(raw: Mapping[str, Any]) -> Dict[str, ProviderSpec]:
    """Builds ProviderSpec objects from a config mapping, merging built-ins."""
    providers = _builtin_providers()
    for name, value in (raw or {}).items():
        if isinstance(value, ProviderSpec):
            providers[name] = value
            continue
        if not isinstance(value, dict):
            raise ValueError(f"provider {name!r} must be an object")
        known = {k: v for k, v in value.items() if k in ProviderSpec.__dataclass_fields__}
        unknown = set(value) - set(known)
        if unknown:
            raise ValueError(f"provider {name!r} has unknown keys: {sorted(unknown)}")
        merged = providers.get(name)
        if merged is None:
            merged = ProviderSpec(type="openai", key_env=f"{name.upper().replace('-', '_')}_API_KEY",
                                  key_file=Path.home() / ".loom" / f"{name}.key")
        providers[name] = replace(merged, **known)
    return providers


@dataclass(frozen=True)
class HarnessConfig:
    """Immutable harness settings."""

    provider: str = "ollama"
    model: str = ""
    base_url: str = "http://127.0.0.1:11434"
    providers: Dict[str, ProviderSpec] = field(default_factory=dict)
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
        object.__setattr__(self, "workspace", Path(self.workspace).expanduser().resolve())
        object.__setattr__(self, "session_dir", Path(self.session_dir).expanduser())
        providers = {**_builtin_providers(), **self.providers}
        object.__setattr__(self, "providers", providers)
        if self.provider not in providers:
            raise ValueError(f"unknown provider {self.provider!r}; configured: {sorted(providers)}")

    def resolve_provider(self, name: Optional[str] = None) -> tuple[ProviderSpec, str]:
        """Returns the spec and effective model for a provider name."""
        key = name or self.provider
        spec = self.providers.get(key)
        if spec is None:
            raise ValueError(f"unknown provider {key!r}; configured: {sorted(self.providers)}")
        model = self.model or spec.model
        if not model:
            raise ValueError(f"provider {key!r} has no model; pass --model or set model in harness.json")
        return spec, model

    @property
    def active_model(self) -> str:
        try:
            return self.resolve_provider()[1]
        except ValueError:
            return self.model

    def key_file_for(self, name: Optional[str] = None) -> Path:
        spec = self.providers[name or self.provider]
        return Path(spec.key_file or (Path.home() / ".loom" / f"{name or self.provider}.key")).expanduser()

    def with_overrides(self, **kwargs: Any) -> "HarnessConfig":
        clean = {k: v for k, v in kwargs.items() if v is not None}
        return replace(self, **clean)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["workspace"] = str(self.workspace)
        data["session_dir"] = str(self.session_dir)
        data["providers"] = {name: spec.to_dict() for name, spec in self.providers.items()}
        return data


def load_config(path: Optional[Path] = None) -> HarnessConfig:
    """Loads JSON config and applies LOOM_HARNESS_* overrides.

    The config file can be overridden with LOOM_HARNESS_CONFIG (useful for
    per-project profiles and tests).
    """
    cfg_path = Path(path) if path else Path(os.environ.get("LOOM_HARNESS_CONFIG") or CONFIG_PATH)
    values: Dict[str, Any] = {}
    if cfg_path.exists():
        raw = json.loads(cfg_path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError(f"{cfg_path} must contain a JSON object")
        providers = raw.pop("providers", None)
        if providers is not None:
            if not isinstance(providers, dict):
                raise ValueError(f"{cfg_path}: providers must be an object")
            values["providers"] = parse_providers(providers)
        values.update({k: v for k, v in raw.items() if k in HarnessConfig.__dataclass_fields__})

    env_map = {
        "LOOM_HARNESS_PROVIDER": ("provider", str),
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
