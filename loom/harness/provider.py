"""Model providers for the ClothOS harness.

Two backends: local Ollama (native /api/chat) and any OpenAI-compatible
endpoint, with OpenRouter as the shipping preset. The protocol is deliberately
small so the agent loop stays provider-agnostic: implement
chat(messages, tools) and return an assistant message dict.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol

import httpx

DEFAULT_OPENROUTER_URL = "https://openrouter.ai/api/v1"
DEFAULT_KEY_PATH = Path.home() / ".loom" / "openrouter.key"


class ProviderError(RuntimeError):
    """Raised when the model backend cannot answer."""


class ChatProvider(Protocol):
    def chat(self, messages: List[Dict[str, Any]], tools: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        ...


def load_api_key(
    explicit: Optional[str] = None,
    path: Optional[Path | str] = None,
    env_var: str = "OPENROUTER_API_KEY",
) -> str:
    """Resolves an API key from an explicit value, the environment, or a key file.

    Precedence: explicit argument, then OPENROUTER_API_KEY, then the key file
    (default ~/.loom/openrouter.key). Only the first non-empty line that is not
    a comment is used, so trailing newlines or a header line are harmless.
    """
    if explicit and explicit.strip():
        return explicit.strip()
    value = os.environ.get(env_var)
    if value and value.strip():
        return value.strip()
    key_path = Path(path or DEFAULT_KEY_PATH).expanduser()
    if key_path.exists():
        for line in key_path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                return line
    raise ProviderError(
        f"no API key for {env_var}: set the {env_var} environment variable "
        f"or write the key to {key_path}"
    )


def write_api_key(key: str, path: Optional[Path | str] = None) -> Path:
    """Stores an API key in the key file with user-only permissions.

    Returns the resolved path. Raises ProviderError for an empty key.
    """
    cleaned = (key or "").strip()
    if not cleaned:
        raise ProviderError("API key must not be empty")
    key_path = Path(path or DEFAULT_KEY_PATH).expanduser()
    key_path.parent.mkdir(parents=True, exist_ok=True)
    key_path.write_text(cleaned + "\n", encoding="utf-8")
    try:
        key_path.chmod(0o600)
    except OSError:
        pass
    return key_path


def to_openai_messages(messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Normalises harness messages into the OpenAI chat-completions schema.

    The agent records tool results as {"role": "tool", "tool_name": ...}
    (Ollama's shape). OpenAI-compatible APIs require a tool_call_id that
    matches the assistant call, so ids are tracked in order and synthesised
    when a provider omitted them.
    """
    converted: List[Dict[str, Any]] = []
    pending_ids: List[str] = []
    for message in messages:
        role = message.get("role")
        content = message.get("content") or ""
        if role == "tool":
            call_id = message.get("tool_call_id")
            if not call_id:
                call_id = pending_ids.pop(0) if pending_ids else f"call_{len(converted)}"
            converted.append({"role": "tool", "tool_call_id": call_id, "content": content})
            continue
        if role == "assistant":
            record: Dict[str, Any] = {"role": "assistant", "content": content}
            calls: List[Dict[str, Any]] = []
            pending_ids = []
            for index, call in enumerate(message.get("tool_calls") or []):
                function = call.get("function") or {}
                arguments = function.get("arguments")
                if not isinstance(arguments, str):
                    arguments = json.dumps(arguments or {}, ensure_ascii=False)
                call_id = call.get("id") or f"call_{len(converted)}_{index}"
                calls.append(
                    {
                        "id": call_id,
                        "type": "function",
                        "function": {"name": function.get("name", ""), "arguments": arguments},
                    }
                )
                pending_ids.append(call_id)
            if calls:
                record["tool_calls"] = calls
            converted.append(record)
            continue
        converted.append({"role": role or "user", "content": content})
    return converted


@dataclass
class OllamaProvider:
    """Minimal Ollama client using the native /api/chat tool protocol."""

    base_url: str = "http://127.0.0.1:11434"
    model: str = "qwen2.5:7b"
    timeout_s: int = 180
    temperature: float = 0.2
    transport: Optional[httpx.BaseTransport] = None

    def _client(self) -> httpx.Client:
        return httpx.Client(base_url=self.base_url.rstrip("/"), timeout=self.timeout_s, transport=self.transport)

    def health(self) -> bool:
        try:
            with self._client() as client:
                return client.get("/api/tags").status_code == 200
        except httpx.HTTPError:
            return False

    def list_models(self) -> List[str]:
        try:
            with self._client() as client:
                response = client.get("/api/tags")
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise ProviderError(f"Ollama is not reachable at {self.base_url}: {exc}") from exc
        payload = response.json()
        return sorted(item.get("name", "") for item in payload.get("models", []) if item.get("name"))

    def chat(self, messages: List[Dict[str, Any]], tools: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        body: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": self.temperature},
        }
        if tools:
            body["tools"] = tools
        try:
            with self._client() as client:
                response = client.post("/api/chat", json=body)
        except httpx.TimeoutException as exc:
            raise ProviderError(f"model {self.model} timed out after {self.timeout_s}s") from exc
        except httpx.HTTPError as exc:
            raise ProviderError(f"cannot reach Ollama at {self.base_url}: {exc}") from exc

        if response.status_code == 404:
            available = ", ".join(self.list_models()) or "none"
            raise ProviderError(f"model {self.model!r} is not installed. Available: {available}")
        if response.status_code >= 400:
            raise ProviderError(f"Ollama returned {response.status_code}: {response.text[:300]}")

        payload = response.json()
        message = payload.get("message")
        if not isinstance(message, dict):
            raise ProviderError("Ollama response did not include a message")
        return message


@dataclass
class OpenAICompatibleProvider:
    """OpenAI-compatible chat client (OpenRouter by default).

    Works with any endpoint that speaks /chat/completions; point base_url at
    OpenAI, Together, vLLM, or llama.cpp's server to reuse it.
    """

    api_key: str = ""
    model: str = "qwen/qwen3-coder-30b-a3b-instruct"
    base_url: str = DEFAULT_OPENROUTER_URL
    timeout_s: int = 180
    temperature: float = 0.2
    max_tokens: Optional[int] = None
    referer: str = "https://github.com/loom-fabric"
    title: str = "LoomCode"
    transport: Optional[httpx.BaseTransport] = None
    extra_headers: Dict[str, str] = field(default_factory=dict)

    def _headers(self) -> Dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": self.referer,
            "X-Title": self.title,
        }
        headers.update(self.extra_headers)
        return headers

    def _client(self) -> httpx.Client:
        return httpx.Client(
            base_url=self.base_url.rstrip("/"),
            timeout=self.timeout_s,
            headers=self._headers(),
            transport=self.transport,
        )

    def health(self) -> bool:
        """Checks the key with OpenRouter's /key endpoint (no tokens spent)."""
        try:
            with self._client() as client:
                response = client.get("/key")
        except httpx.HTTPError:
            return False
        if response.status_code != 200:
            return False
        try:
            payload = response.json()
        except ValueError:
            return True
        data = payload.get("data") if isinstance(payload, dict) else None
        return not (isinstance(data, dict) and data.get("disabled"))

    def list_models(self) -> List[str]:
        try:
            with self._client() as client:
                response = client.get("/models")
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise ProviderError(f"cannot list models from {self.base_url}: {exc}") from exc
        payload = response.json()
        return sorted(item.get("id", "") for item in payload.get("data", []) if item.get("id"))

    def chat(self, messages: List[Dict[str, Any]], tools: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        body: Dict[str, Any] = {
            "model": self.model,
            "messages": to_openai_messages(messages),
            "temperature": self.temperature,
            "stream": False,
        }
        if tools:
            body["tools"] = tools
            body["tool_choice"] = "auto"
        if self.max_tokens:
            body["max_tokens"] = self.max_tokens
        try:
            with self._client() as client:
                response = client.post("/chat/completions", json=body)
        except httpx.TimeoutException as exc:
            raise ProviderError(f"model {self.model} timed out after {self.timeout_s}s") from exc
        except httpx.HTTPError as exc:
            raise ProviderError(f"cannot reach {self.base_url}: {exc}") from exc

        if response.status_code >= 400:
            raise ProviderError(f"{self.base_url} returned {response.status_code}: {_error_detail(response)}")

        payload = response.json()
        choices = payload.get("choices") or []
        if not choices:
            raise ProviderError(f"response contained no choices: {str(payload)[:300]}")
        message = choices[0].get("message") or {}

        calls: List[Dict[str, Any]] = []
        for index, call in enumerate(message.get("tool_calls") or []):
            function = call.get("function") or {}
            arguments = function.get("arguments")
            if not isinstance(arguments, str):
                arguments = json.dumps(arguments or {}, ensure_ascii=False)
            calls.append(
                {
                    "id": call.get("id") or f"call_{index}",
                    "type": "function",
                    "function": {"name": function.get("name", ""), "arguments": arguments},
                }
            )

        result: Dict[str, Any] = {"role": "assistant", "content": message.get("content") or ""}
        if calls:
            result["tool_calls"] = calls
        usage = payload.get("usage")
        if usage:
            result["usage"] = usage
        return result


def _error_detail(response: httpx.Response) -> str:
    try:
        payload = response.json()
    except ValueError:
        return response.text[:300]
    if isinstance(payload, dict):
        error = payload.get("error")
        if isinstance(error, dict):
            return str(error.get("message") or error)[:300]
        if isinstance(error, str):
            return error[:300]
    return str(payload)[:300]


def build_provider(config: Any, name: Optional[str] = None) -> ChatProvider:
    """Constructs the provider named by config.provider (or the given name)."""
    key = name or getattr(config, "provider", "ollama")
    try:
        spec, model = config.resolve_provider(key)
    except ValueError as exc:
        raise ProviderError(str(exc)) from exc

    if spec.type == "ollama":
        return OllamaProvider(
            base_url=spec.base_url or "http://127.0.0.1:11434",
            model=model,
            timeout_s=config.request_timeout_s,
            temperature=config.temperature,
        )

    env_var = spec.key_env or f"{key.upper().replace('-', '_')}_API_KEY"
    api_key = load_api_key(None, spec.key_file, env_var)
    return OpenAICompatibleProvider(
        api_key=api_key,
        model=model,
        base_url=spec.base_url or DEFAULT_OPENROUTER_URL,
        timeout_s=config.request_timeout_s,
        temperature=config.temperature,
        referer=spec.referer or "https://github.com/loom-fabric",
        title=spec.title or "LoomCode",
    )


OpenRouterProvider = OpenAICompatibleProvider


def parse_tool_arguments(call: Dict[str, Any]) -> Dict[str, Any]:
    """Normalises the arguments field of a tool call from any provider."""
    function = call.get("function") or {}
    arguments = function.get("arguments", {})
    if isinstance(arguments, str):
        try:
            arguments = json.loads(arguments or "{}")
        except json.JSONDecodeError as exc:
            raise ProviderError(f"tool arguments are not valid JSON: {exc}") from exc
    if not isinstance(arguments, dict):
        raise ProviderError("tool arguments must be an object")
    return arguments
