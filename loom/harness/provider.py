"""Model providers for the ClothOS harness.

Only Ollama is implemented today; the protocol is intentionally small so a
second backend (OpenAI-compatible endpoint, llama.cpp server) can be added
without touching the agent loop.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Protocol

import httpx


class ProviderError(RuntimeError):
    """Raised when the model backend cannot answer."""


class ChatProvider(Protocol):
    def chat(self, messages: List[Dict[str, Any]], tools: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        ...


@dataclass
class OllamaProvider:
    """Minimal Ollama client using the native /api/chat tool protocol."""

    base_url: str = "http://127.0.0.1:11434"
    model: str = "qwen2.5:7b"
    timeout_s: int = 180
    temperature: float = 0.2

    def _client(self) -> httpx.Client:
        return httpx.Client(base_url=self.base_url.rstrip("/"), timeout=self.timeout_s)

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


def parse_tool_arguments(call: Dict[str, Any]) -> Dict[str, Any]:
    """Normalises the arguments field of an Ollama tool call."""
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
