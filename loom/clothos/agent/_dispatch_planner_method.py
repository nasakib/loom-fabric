"""Iterative-planner dispatch as a reusable mixin.

Factored out of ``loom.clothos.agent.cli`` so a model-head dispatcher can pick up
the planner loop without importing the CLI module at import time. Mix it into a
class that already provides ``dispatch_query``.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional


class PlannerDispatchMixin:
    @classmethod
    def dispatch_planner_query(
        cls,
        messages: List[Dict[str, str]],
        prompt_hint: str = "",
        timeout: Optional[float] = None,
        *,
        max_steps: int = 6,
        tools: Optional[Any] = None,
    ) -> Optional[str]:
        """Iterative-planner dispatch: prompt -> analyze -> (head + tools) per step -> adjust.

        Falls back to the existing auto-mode head selection if the planner
        dispatcher or its required tool registry is unavailable, so this
        method is always safe to call.
        """
        from loom.clothos.agent.cli import think

        try:
            from loom.clothos.agent.planner_dispatch import dispatch_with_planner  # type: ignore
        except Exception as e:  # noqa: BLE001
            think.warn(f"[planner] dispatcher unavailable, falling back: {e}")
            return cls.dispatch_query(messages, prompt_hint=prompt_hint, timeout=timeout)

        # Acquire the global ToolRegistry if one wasn't passed in.
        tool_registry = tools
        if tool_registry is None:
            try:
                from loom.clothos.agent.cli import _global_tool_registry  # type: ignore

                tool_registry = _global_tool_registry()
            except Exception:
                tool_registry = None
        if tool_registry is None:
            # Without a tool registry the planner can't run its side-effects;
            # degrade to a one-shot head selection + LLM call.
            think.warn("[planner] no tool registry available, falling back to auto dispatch")
            return cls.dispatch_query(messages, prompt_hint=prompt_hint, timeout=timeout)

        # Build a head_query closure that uses ModelHead.query with the
        # current messages + the in-progress scratchpad.
        from loom.clothos.agent.cli import ModelHead  # type: ignore  # local

        def _head_query(head_label: str, msgs: List[Dict[str, str]]) -> Optional[str]:
            try:
                head = ModelHead.mount(head_label)
            except Exception as e:  # noqa: BLE001
                think.warn(f"[planner] mount {head_label} failed: {e}")
                return None
            try:
                return head.query(msgs, timeout=timeout, needed=True)
            except Exception as e:  # noqa: BLE001
                think.warn(f"[planner] head query failed: {e}")
                return None

        reply = dispatch_with_planner(
            messages=messages,
            prompt_hint=prompt_hint or (messages[-1].get('content', '') if messages else ''),
            tools=tool_registry,
            max_steps=max_steps,
            head_query=_head_query,
        )
        return reply
