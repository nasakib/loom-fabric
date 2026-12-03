"""Smoke test for the planner-driven dispatcher. No LLM, no real tools."""
from __future__ import annotations

import json
from typing import Any, Dict, List

import pytest

from loom.clothos.planner import (
    PHASE_TRIAGE, PHASE_INVESTIGATE, PHASE_EXECUTE,
    PHASE_DEEPEN, PHASE_SYNTHESIZE, PHASE_DONE,
)
from loom.clothos.agent.planner_dispatch import (
    dispatch_with_planner, StepRunner, TOOL_ARG_BUILDERS,
    _coerce_to_text,
)


class FakeToolRegistry:
    """Stand-in for ToolRegistry.execute. Records calls + returns canned data."""

    def __init__(self):
        self.calls: List[Dict[str, Any]] = []

    def execute(self, name: str, **kwargs) -> Dict[str, Any]:
        self.calls.append({"name": name, "kwargs": kwargs})
        # Mimic real tools: return a dict with "output" or domain fields.
        if name == "drill":
            return {"borehole_id": "b-1", "layers": [{"depth": 0},
                                                       {"depth": 1}]}
        if name == "wrench":
            return {"output": "schema tightened, frozen=True"}
        if name == "epistemic_audit":
            return {"rubbish_score": 0.07, "verdict": "PLAUSIBLE"}
        if name == "nexus_formal_verify":
            return {"verified": True, "proof_steps": 12}
        if name == "codebase_analyze_entire":
            return {"files_scanned": 142, "hotspots": ["module x"]}
        return {"output": f"fake {name} ran"}


def test_dispatch_completes_simple_prompt():
    tools = FakeToolRegistry()
    reply = dispatch_with_planner(
        messages=[{"role": "user", "content": "refactor this Python module"}],
        prompt_hint="refactor this Python module",
        tools=tools,
        max_steps=5,
    )
    assert reply is not None
    # Tool should have been invoked at least once
    assert any(c["name"] == "codebase_analyze_entire" for c in tools.calls)


def test_dispatch_invokes_drill_when_prompt_asks():
    tools = FakeToolRegistry()
    dispatch_with_planner(
        messages=[{"role": "user",
                   "content": "drill through L0-L4 abstraction layers"}],
        prompt_hint="drill through L0-L4 abstraction layers",
        tools=tools,
        max_steps=4,
    )
    assert any(c["name"] == "drill" for c in tools.calls)


def test_dispatch_invoke_wrench_for_schema_prompt():
    tools = FakeToolRegistry()
    dispatch_with_planner(
        messages=[{"role": "user",
                   "content": "clamp the schema with a pydantic frozen model"}],
        prompt_hint="clamp the schema with a pydantic frozen model",
        tools=tools,
        max_steps=4,
    )
    assert any(c["name"] == "wrench" for c in tools.calls)


def test_dispatch_returns_none_when_no_tools_or_head():
    """With no head_query and no tools selected, return may be None or empty."""
    tools = FakeToolRegistry()
    reply = dispatch_with_planner(
        messages=[{"role": "user", "content": "ping"}],
        prompt_hint="ping",
        tools=tools,
        max_steps=3,
        head_query=None,  # no head query
    )
    # ping: greeting -> fast path, no tools selected, no head queried.
    # accumulated_text() may be empty -> None.
    assert reply is None or isinstance(reply, str)


def test_dispatch_includes_tool_observation():
    tools = FakeToolRegistry()
    captured = []

    def on_step(step, obs):
        captured.append((step.phase, step.head_label,
                         [t.name for t in step.tool_calls], obs))

    dispatch_with_planner(
        messages=[{"role": "user", "content": "drill deep"}],
        prompt_hint="drill deep",
        tools=tools,
        max_steps=3,
        on_step=on_step,
    )
    # At least one step should mention drill
    assert any("drill" in tools_called
               for _, _, tools_called, _ in captured)


def test_dispatch_with_custom_head_query():
    tools = FakeToolRegistry()

    def fake_head(label, msgs):
        return f"[{label}] synthesized reply"

    reply = dispatch_with_planner(
        messages=[{"role": "user", "content": "drill deep"}],
        prompt_hint="drill deep",
        tools=tools,
        max_steps=3,
        head_query=fake_head,
    )
    assert reply is not None


def test_tool_arg_builders_cover_all_listed_tools():
    expected = {
        "drill", "wrench", "hammer", "lathe", "ratchet", "chisel",
        "caliper", "vise", "tap_die", "winch", "torque_security",
        "tpu_matmul", "epistemic_audit", "weave_thought",
        "search_internet", "code_interpreter", "nexus_formal_verify",
        "nexus_typemetric_sync", "nexus_ujit_eval",
        "codebase_analyze_entire", "code_genetics_evolve",
    }
    missing = expected - set(TOOL_ARG_BUILDERS.keys())
    assert not missing, f"missing arg builders for: {missing}"


def test_coerce_to_text_handles_common_shapes():
    assert _coerce_to_text("plain") == "plain"
    # Dict with "output" key surfaces the value, not the key name.
    assert _coerce_to_text({"output": "yes"}) == "yes"
    # Dict without a known field falls back to full JSON repr.
    assert _coerce_to_text({"a": 1}).startswith("{")
    # Lists serialize as JSON arrays.
    assert _coerce_to_text([1, 2, 3]).startswith("[")


def test_dispatch_respects_max_steps():
    tools = FakeToolRegistry()
    # Tiny max_steps forces early termination
    reply = dispatch_with_planner(
        messages=[{"role": "user", "content": "complex task"}],
        prompt_hint="complex task",
        tools=tools,
        max_steps=2,
    )
    # Should not raise; may or may not produce a reply depending on
    # tool selection. Just verify no exception.
    assert reply is None or isinstance(reply, str)


def test_dispatch_serializable_session():
    """PlanSession.to_dict should produce JSON after dispatch."""
    tools = FakeToolRegistry()
    import loom.clothos.agent.planner_dispatch as pd
    # Patch to capture session via on_step would require extra plumbing;
    # simplest is to test the session via the planner library directly.
    from loom.clothos.planner import iterative_plan, IterativePlanner
    sess = iterative_plan("test", max_steps=2)
    ip = IterativePlanner()
    while not sess.done():
        step = ip.next_step(sess)
        ip.observe(sess, step, "obs")
    d = sess.to_dict()
    assert json.dumps(d)  # must serialize
