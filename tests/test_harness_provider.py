"""Tests for harness providers, message translation, and key resolution."""

from __future__ import annotations

import json

import httpx
import pytest

from loom.harness.config import HarnessConfig, ProviderSpec, parse_providers
from loom.harness.endpoint import openai_env, resolve_endpoint
from loom.harness.provider import (
    OpenAICompatibleProvider,
    OpenRouterProvider,
    ProviderError,
    build_provider,
    load_api_key,
    to_openai_messages,
    write_api_key,
)


def test_to_openai_messages_links_tool_results_to_calls():
    messages = [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": "read it"},
        {
            "role": "assistant",
            "content": "looking",
            "tool_calls": [
                {
                    "id": "call_a",
                    "type": "function",
                    "function": {"name": "read_file", "arguments": '{"path": "a.py"}'},
                },
                {"type": "function", "function": {"name": "list_dir", "arguments": {"path": "."}}},
            ],
        },
        {"role": "tool", "tool_name": "read_file", "content": "contents"},
        {"role": "tool", "tool_name": "list_dir", "content": "a.py\nb.py"},
    ]
    converted = to_openai_messages(messages)
    assistant = converted[2]
    assert assistant["tool_calls"][0]["id"] == "call_a"
    assert assistant["tool_calls"][1]["function"]["arguments"] == '{"path": "."}'
    assert converted[3] == {"role": "tool", "tool_call_id": "call_a", "content": "contents"}
    assert converted[4]["tool_call_id"] == assistant["tool_calls"][1]["id"]


def test_openrouter_chat_normalises_tool_calls():
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert body["model"] == "qwen/qwen3-coder-30b-a3b-instruct"
        assert body["tools"] and body["tool_choice"] == "auto"
        assert body["messages"][1] == {"role": "user", "content": "list files"}
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": "",
                            "tool_calls": [
                                {"id": "gen-1", "type": "function",
                                 "function": {"name": "list_dir", "arguments": "{\"path\": \".\"}"}}
                            ],
                        }
                    }
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5},
            },
        )

    provider = OpenRouterProvider(
        api_key="sk-or-test",
        model="qwen/qwen3-coder-30b-a3b-instruct",
        transport=httpx.MockTransport(handler),
    )
    reply = provider.chat(
        [{"role": "system", "content": "sys"}, {"role": "user", "content": "list files"}],
        tools=[{"type": "function", "function": {"name": "list_dir", "parameters": {"type": "object"}}}],
    )
    assert reply["content"] == ""
    call = reply["tool_calls"][0]
    assert call["id"] == "gen-1"
    assert call["function"]["name"] == "list_dir"
    assert json.loads(call["function"]["arguments"]) == {"path": "."}
    assert reply["usage"]["prompt_tokens"] == 10


def test_openrouter_error_surfaces_provider_message():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(402, json={"error": {"message": "Insufficient credits"}})

    provider = OpenRouterProvider(api_key="sk-or-test", model="x/y", transport=httpx.MockTransport(handler))
    with pytest.raises(ProviderError) as excinfo:
        provider.chat([{"role": "user", "content": "hi"}])
    assert "Insufficient credits" in str(excinfo.value)


def test_load_api_key_precedence(tmp_path, monkeypatch):
    key_file = tmp_path / "openrouter.key"
    key_file.write_text("# comment\nsk-or-from-file\n", encoding="utf-8")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    assert load_api_key(None, key_file) == "sk-or-from-file"
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-from-env")
    assert load_api_key(None, key_file) == "sk-or-from-env"
    assert load_api_key("sk-or-explicit", key_file) == "sk-or-explicit"


def test_load_api_key_missing_raises(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(ProviderError):
        load_api_key(None, tmp_path / "absent.key")


def test_config_resolves_provider_default_model():
    config = HarnessConfig(provider="openrouter")
    spec, model = config.resolve_provider()
    assert spec.type == "openai"
    assert model == "qwen/qwen3-coder-30b-a3b-instruct"
    assert config.active_model == model
    with pytest.raises(ValueError):
        HarnessConfig(provider="bedrock")


def test_config_accepts_custom_provider(tmp_path):
    config = HarnessConfig(
        provider="vllm",
        providers={
            "vllm": ProviderSpec(
                type="openai",
                base_url="http://192.168.99.20:8000/v1",
                model="loom-4b",
                key_env="VLLM_API_KEY",
                key_file=tmp_path / "vllm.key",
            )
        },
    )
    spec, model = config.resolve_provider()
    assert spec.type == "openai"
    assert model == "loom-4b"
    assert "ollama" in config.providers and "openrouter" in config.providers


def test_parse_providers_merges_builtins_and_infers_key_source():
    providers = parse_providers(
        {"deepseek": {"type": "openai", "base_url": "https://api.deepseek.com/v1", "model": "deepseek-chat"}}
    )
    assert "ollama" in providers and "openrouter" in providers
    assert providers["deepseek"].key_env == "DEEPSEEK_API_KEY"
    with pytest.raises(ValueError):
        parse_providers({"broken": {"bogus": True}})


def test_write_api_key_roundtrip(tmp_path, monkeypatch):
    # An earlier test may leave OPENROUTER_API_KEY in the environment;
    # the key-file roundtrip must be verified against the file alone.
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    target = tmp_path / "nested" / "openrouter.key"
    written = write_api_key("  sk-or-roundtrip  ", target)
    assert written == target
    assert target.read_text(encoding="utf-8").strip() == "sk-or-roundtrip"
    assert load_api_key(None, target) == "sk-or-roundtrip"


def test_write_api_key_rejects_empty(tmp_path):
    with pytest.raises(ProviderError):
        write_api_key("   ", tmp_path / "k")


def test_build_provider_selects_openrouter(tmp_path, monkeypatch):
    key_file = tmp_path / "openrouter.key"
    key_file.write_text("sk-or-file", encoding="utf-8")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    config = HarnessConfig(
        provider="openrouter",
        providers={
            "openrouter": ProviderSpec(
                type="openai",
                base_url="https://openrouter.ai/api/v1",
                model="qwen/qwen3-coder-30b-a3b-instruct",
                key_env="OPENROUTER_API_KEY",
                key_file=key_file,
            )
        },
    )
    provider = build_provider(config)
    assert isinstance(provider, OpenAICompatibleProvider)
    assert provider.api_key == "sk-or-file"


def test_build_provider_respects_per_provider_key_env(tmp_path, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-deepseek")
    config = HarnessConfig(
        provider="deepseek",
        providers={
            "deepseek": ProviderSpec(
                type="openai",
                base_url="https://api.deepseek.com/v1",
                model="deepseek-chat",
                key_env="DEEPSEEK_API_KEY",
                key_file=tmp_path / "absent.key",
            )
        },
    )
    provider = build_provider(config)
    assert isinstance(provider, OpenAICompatibleProvider)
    assert provider.api_key == "sk-deepseek"
    assert provider.base_url == "https://api.deepseek.com/v1"


def test_resolve_endpoint_ollama_default():
    endpoint = resolve_endpoint(HarnessConfig())
    assert endpoint.type == "ollama"
    assert endpoint.provider == "ollama"
    assert endpoint.model == "qwen2.5:7b"
    assert endpoint.chat_url.endswith("/api/chat")


def test_openai_env_for_ollama_uses_v1_surface():
    endpoint = resolve_endpoint(HarnessConfig())
    env = openai_env(endpoint)
    assert env["OPENAI_BASE_URL"] == "http://127.0.0.1:11434/v1"
    assert env["OPENAI_API_KEY"] == "ollama"
    assert env["OPENAI_MODEL"] == "qwen2.5:7b"


def test_resolve_endpoint_named_peer(tmp_path):
    config = HarnessConfig(
        provider="ollama",
        providers={
            "ryzen": ProviderSpec(
                type="ollama",
                base_url="http://100.74.98.21:11434",
                model="qwen2.5-coder:7b",
            )
        },
    )
    endpoint = resolve_endpoint(config, "ryzen")
    assert endpoint.chat_url == "http://100.74.98.21:11434/api/chat"
    assert endpoint.model == "qwen2.5-coder:7b"


def test_resolve_endpoint_openai_and_env(tmp_path, monkeypatch):
    key_file = tmp_path / "or.key"
    key_file.write_text("sk-or-endpoint\n", encoding="utf-8")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    config = HarnessConfig(
        provider="openrouter",
        providers={
            "openrouter": ProviderSpec(
                type="openai",
                base_url="https://openrouter.ai/api/v1",
                model="qwen/qwen3-coder-30b-a3b-instruct",
                key_env="OPENROUTER_API_KEY",
                key_file=key_file,
            )
        },
    )
    endpoint = resolve_endpoint(config)
    assert endpoint.chat_url == "https://openrouter.ai/api/v1/chat/completions"
    env = openai_env(endpoint)
    assert env["OPENAI_BASE_URL"] == "https://openrouter.ai/api/v1"
    assert "OPENAI_API_KEY" not in env
    assert env["OPENAI_API_KEY_ENV"] == "OPENROUTER_API_KEY"
    assert openai_env(endpoint, with_secret=True)["OPENAI_API_KEY"] == "sk-or-endpoint"


def test_build_provider_unknown_name_raises():
    config = HarnessConfig()
    with pytest.raises(ProviderError):
        build_provider(config, "nope")
