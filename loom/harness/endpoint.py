"""Transport-neutral view of the active provider.

Other ClothOS components (FastAPI gateway, Ray actors, shell scripts) should
read the backend from the same registry the harness uses instead of hardcoding
a URL. resolve_endpoint() returns everything needed to talk to the model:
transport, base URL, model id, and where the key lives.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, Optional

from loom.harness.config import HarnessConfig, load_config
from loom.harness.provider import load_api_key


@dataclass(frozen=True)
class Endpoint:
    """A resolved provider: enough to build a client, without the secret."""

    provider: str
    type: str
    base_url: str
    model: str
    key_env: str = ""
    key_file: str = ""

    @property
    def chat_url(self) -> str:
        if self.type == "ollama":
            return self.base_url.rstrip("/") + "/api/chat"
        return self.base_url.rstrip("/") + "/chat/completions"

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["chat_url"] = self.chat_url
        return data


def resolve_endpoint(config: Optional[HarnessConfig] = None, name: Optional[str] = None) -> Endpoint:
    """Resolves the active (or named) provider into an Endpoint."""
    settings = config or load_config()
    spec, model = settings.resolve_provider(name)
    provider_name = name or settings.provider
    return Endpoint(
        provider=provider_name,
        type=spec.type,
        base_url=spec.base_url,
        model=model,
        key_env=spec.key_env if spec.type == "openai" else "",
        key_file=str(spec.key_file or settings.key_file_for(provider_name)) if spec.type == "openai" else "",
    )


def api_key_for(endpoint: Endpoint) -> str:
    """Reads the endpoint's key. Only openai-type endpoints need one."""
    if endpoint.type != "openai":
        return ""
    return load_api_key(None, endpoint.key_file or None, endpoint.key_env or "OPENAI_API_KEY")


def openai_env(endpoint: Endpoint, with_secret: bool = False) -> Dict[str, str]:
    """Environment variables an OpenAI SDK or LiteLLM client can consume.

    with_secret=False keeps the secret out of the output; the caller then reads
    it from the named environment variable or key file.
    """
    if endpoint.type == "ollama":
        # Ollama exposes an OpenAI-compatible surface under /v1; the key is ignored.
        return {
            "OPENAI_BASE_URL": endpoint.base_url.rstrip("/") + "/v1",
            "OPENAI_MODEL": endpoint.model,
            "OPENAI_API_KEY": "ollama",
        }
    env = {"OPENAI_BASE_URL": endpoint.base_url, "OPENAI_MODEL": endpoint.model}
    if with_secret:
        env["OPENAI_API_KEY"] = api_key_for(endpoint)
    elif endpoint.key_env:
        env["OPENAI_API_KEY_ENV"] = endpoint.key_env
    return env
