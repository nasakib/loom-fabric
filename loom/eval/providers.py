"""Model access for evaluations: an OpenAI-compatible endpoint, or Ollama native.

No SDK, no new dependency: one function that turns a prompt into text, with a
timeout so a wedged model fails the case instead of hanging the suite.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Callable

DEFAULT_TIMEOUT = 120.0


class ProviderError(RuntimeError):
    pass


def _post(url: str, payload: dict, timeout: float) -> dict:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:300]
        raise ProviderError(f"HTTP {exc.code}: {detail}") from exc
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise ProviderError(str(exc)) from exc


def openai_compatible(base_url: str, model: str, timeout: float = DEFAULT_TIMEOUT) -> Callable[[str], str]:
    """Completer for the Loom gateway or any OpenAI-compatible server."""
    url = base_url.rstrip("/") + "/chat/completions"

    def complete(prompt: str) -> str:
        data = _post(
            url,
            {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0,
                "max_tokens": 512,
            },
            timeout,
        )
        try:
            return data["choices"][0]["message"].get("content") or ""
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError(f"unexpected response shape: {data}") from exc

    return complete


def ollama_native(base_url: str, model: str, timeout: float = DEFAULT_TIMEOUT) -> Callable[[str], str]:
    """Completer for Ollama's own ``/api/chat``."""
    url = base_url.rstrip("/") + "/api/chat"

    def complete(prompt: str) -> str:
        data = _post(
            url,
            {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
                "options": {"temperature": 0},
            },
            timeout,
        )
        message = data.get("message") or {}
        return str(message.get("content") or "")

    return complete
