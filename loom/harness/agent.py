"""Tool-calling agent loop for the ClothOS harness."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from loom.harness.config import HarnessConfig
from loom.harness.provider import ChatProvider, ProviderError, parse_tool_arguments
from loom.harness.session import Session
from loom.harness.tools import WorkspaceTools


class AgentError(RuntimeError):
    """Raised when the agent cannot complete a run."""


@dataclass
class RunResult:
    text: str
    steps: int
    tool_calls: int
    session_id: Optional[str] = None
    messages: List[Dict[str, Any]] = field(default_factory=list)


SYSTEM_PROMPT = """You are Loom, the ClothOS coding agent running on the user's machine.

Workspace: {workspace}
Permission mode: {permission}

Operating rules:
1. Inspect before changing: use list_dir/read_file/grep to learn the code.
2. Prefer small, targeted edits with edit_file; use write_file for new files.
3. Use run_command to verify changes (tests, linters, builds). Report real output.
4. Never claim a command or test succeeded unless you ran it and saw the result.
5. Do not touch secrets or files outside the workspace.
6. When the task is complete, reply with a short summary: what changed, and how
   the user can verify it. No filler, no invented metrics.

You have tools available. Call them one step at a time; tool results will be
returned to you before you continue.
"""


class HarnessAgent:
    """Minimal, auditable tool loop around a chat provider."""

    def __init__(
        self,
        provider: ChatProvider,
        tools: WorkspaceTools,
        config: HarnessConfig,
        *,
        session: Optional[Session] = None,
        on_event: Optional[Callable[[Dict[str, Any]], None]] = None,
    ) -> None:
        self.provider = provider
        self.tools = tools
        self.config = config
        self.session = session
        self.on_event = on_event or (lambda event: None)

    def _system_prompt(self) -> str:
        return SYSTEM_PROMPT.format(workspace=self.config.workspace, permission=self.config.permission)

    def run(self, prompt: str, history: Optional[List[Dict[str, Any]]] = None) -> RunResult:
        if not prompt.strip():
            raise AgentError("prompt must not be empty")

        messages: List[Dict[str, Any]] = [{"role": "system", "content": self._system_prompt()}]
        messages.extend(history or [])
        messages.append({"role": "user", "content": prompt})
        if self.session:
            self.session.append("user", prompt)

        tool_calls = 0
        for step in range(1, self.config.max_steps + 1):
            try:
                message = self.provider.chat(messages, tools=self.tools.schemas())
            except ProviderError as exc:
                raise AgentError(str(exc)) from exc

            content = message.get("content") or ""
            calls = message.get("tool_calls") or []
            assistant_record: Dict[str, Any] = {"role": "assistant", "content": content}
            if calls:
                assistant_record["tool_calls"] = calls
            messages.append(assistant_record)

            if content.strip():
                self.on_event({"type": "assistant", "text": content, "step": step})

            if not calls:
                if self.session:
                    self.session.append("assistant", content, step=step)
                self.on_event({"type": "final", "text": content, "step": step})
                return RunResult(
                    text=content,
                    steps=step,
                    tool_calls=tool_calls,
                    session_id=self.session.session_id if self.session else None,
                    messages=messages,
                )

            for call in calls:
                function = call.get("function") or {}
                name = function.get("name") or ""
                try:
                    arguments = parse_tool_arguments(call)
                except ProviderError as exc:
                    result = f"ERROR: {exc}"
                else:
                    self.on_event({"type": "tool_call", "name": name, "arguments": arguments, "step": step})
                    result = self.tools.execute(name, arguments)
                tool_calls += 1
                messages.append({"role": "tool", "tool_name": name, "content": result})
                if self.session:
                    self.session.append("tool", result, tool=name, step=step)
                self.on_event({"type": "tool_result", "name": name, "text": result, "step": step})

        raise AgentError(f"step limit reached ({self.config.max_steps}) without a final answer")
