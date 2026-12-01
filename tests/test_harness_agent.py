"""Tests for harness sessions and the agent loop."""

from __future__ import annotations

from loom.harness.agent import AgentError, HarnessAgent
from loom.harness.config import HarnessConfig
from loom.harness.session import SessionStore, redact
from loom.harness.tools import WorkspaceTools


class FakeProvider:
    def __init__(self, messages):
        self.messages = list(messages)
        self.calls = 0

    def chat(self, messages, tools=None):
        self.calls += 1
        return self.messages.pop(0)


def test_agent_executes_tool_then_answers(tmp_path):
    provider = FakeProvider(
        [
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "function": {
                            "name": "write_file",
                            "arguments": {"path": "out.txt", "content": "hello"},
                        }
                    }
                ],
            },
            {"role": "assistant", "content": "done"},
        ]
    )
    config = HarnessConfig(workspace=tmp_path)
    agent = HarnessAgent(provider, WorkspaceTools(tmp_path), config)
    result = agent.run("write a file")
    assert result.text == "done"
    assert result.tool_calls == 1
    assert (tmp_path / "out.txt").read_text(encoding="utf-8") == "hello"


def test_agent_honours_step_limit(tmp_path):
    class LoopProvider:
        def chat(self, messages, tools=None):
            return {
                "role": "assistant",
                "content": "",
                "tool_calls": [{"function": {"name": "list_dir", "arguments": {"path": "."}}}],
            }

    config = HarnessConfig(workspace=tmp_path, max_steps=2)
    agent = HarnessAgent(LoopProvider(), WorkspaceTools(tmp_path), config)
    try:
        agent.run("loop")
    except AgentError as exc:
        assert "step limit" in str(exc)
    else:
        raise AssertionError("expected AgentError")


def test_session_redacts_secrets(tmp_path):
    store = SessionStore(tmp_path / "sessions")
    session = store.create(model="qwen2.5:7b", workspace=tmp_path)
    session.append("user", "key sk-abcdefghijklmnop1234567890")
    contents = session.path.read_text(encoding="utf-8")
    assert "sk-abcdefghijklmnop1234567890" not in contents
    assert "[REDACTED]" in contents


def test_redact_common_shapes():
    assert "ghp_" not in redact("ghp_abcdefghijklmnopqrstuvwxyz0123456789")
    assert "Bearer [REDACTED]" in redact("Authorization: Bearer abcdefghijklmnopqrstuvwxyz")
