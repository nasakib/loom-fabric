"""Tests for the iterative planner.

These are unit tests — no LLM, no GPU, no external services.
"""
from __future__ import annotations

import pytest

from loom.clothos.planner import (
    HEAD_70B, HEAD_SOVEREIGN, HEAD_CODER, HEAD_FAST,
    PHASE_TRIAGE, PHASE_INVESTIGATE, PHASE_EXECUTE,
    PHASE_DEEPEN, PHASE_SYNTHESIZE, PHASE_DONE,
    IterativePlanner, PlanSession, Planner, PlanStep,
    PromptAnalyzer, ToolSelector, HeadSelector, ToolCall,
    plan_prompt, iterative_plan,
)


# ---------------------------------------------------------------------------
# One-shot planner
# ---------------------------------------------------------------------------
class TestOneShotPlanner:
    def test_greeting_routes_to_fast(self):
        p = plan_prompt("ping")
        assert p.head_label == HEAD_FAST
        assert p.signals.is_greeting is True

    def test_short_substantive_prompt_not_mislabeled_as_greeting(self):
        # "Tricky physics question" is 3 words but has substance.
        p = plan_prompt("Tricky physics question")
        assert p.signals.is_greeting is False
        # Complexity may be brief/moderate depending on heuristics; the key
        # invariant is that no greeting shortcut is taken.
        assert p.signals.complexity in {"brief", "moderate"}

    def test_explicit_70b_keyword_routes_to_70b(self):
        p = plan_prompt("Prove symplectic geometry using the 70B")
        assert p.head_label == HEAD_70B
        assert p.signals.explicit_70b is True

    def test_explicit_cloud_routes_to_gemini(self):
        p = plan_prompt("Use google gemini to summarize this")
        assert p.head_label == "gemini-flash"
        assert p.signals.explicit_cloud is True

    def test_explicit_anthropic_routes_to_anthropic(self):
        p = plan_prompt("Route through the anthropic bridge")
        assert p.head_label == "clothos-anthropic"
        assert p.signals.explicit_anthropic is True

    def test_drill_keyword_pulls_drill_tool_and_70b(self):
        p = plan_prompt("drill through L0-L4 abstraction layers")
        tool_names = [t.name for t in p.tools]
        assert "drill" in tool_names
        assert p.head_label == HEAD_70B  # drill affinity = 70B

    def test_code_intent_routes_to_coder(self):
        p = plan_prompt("refactor this Python module to use dataclasses")
        assert p.signals.intent == "code"
        assert p.head_label == HEAD_CODER

    def test_math_intent_routes_to_formal_verify(self):
        p = plan_prompt("prove Fourier symmetry over L2 Hilbert space")
        tool_names = [t.name for t in p.tools]
        assert "nexus_formal_verify" in tool_names
        # 70B affinity for nexus_formal_verify
        assert p.head_label == HEAD_70B

    def test_context_overflow_routes_to_gemini(self):
        # ~15k tokens: below the 30k overflow threshold.
        below = "lorem ipsum dolor sit amet " * 2300
        p = plan_prompt(below)
        assert p.signals.context_overflow is False
        # ~60k tokens: well above threshold.
        above = below * 4
        p2 = plan_prompt(above)
        assert p2.signals.context_overflow is True
        assert p2.head_label == "gemini-flash"

    def test_available_heads_downgrade(self):
        p = plan_prompt("drill through L0-L4", available_heads=[HEAD_FAST])
        assert p.head_label == HEAD_FAST  # downgraded to nearest available

    def test_tools_are_deduplicated(self):
        p = plan_prompt(
            "wrench the schema and chisel the AST and tighten the joint"
        )
        names = [t.name for t in p.tools]
        assert len(names) == len(set(names))

    def test_to_dict_round_trip(self):
        p = plan_prompt("drill deep")
        d = p.to_dict()
        assert d["head"] == HEAD_70B
        assert "drill" in [t["name"] for t in d["tools"]]
        assert "signals" in d
        assert d["signals"]["intent"] in {"general", "reasoning"}


# ---------------------------------------------------------------------------
# Iterative planner
# ---------------------------------------------------------------------------
def _run_to_done(sess: PlanSession, observations: list[str]) -> None:
    """Drive a session with a fixed list of observations."""
    ip = IterativePlanner()
    i = 0
    while not sess.done():
        step = ip.next_step(sess)
        obs = observations[i] if i < len(observations) else "complete"
        ip.observe(sess, step, obs)
        i += 1


class TestIterativePlanner:
    def test_simple_path_synthesizes(self):
        sess = iterative_plan("Refactor this module", max_steps=6)
        _run_to_done(sess, [
            "I see a Python file that needs refactoring.",
            "Found the global config and the consumer function.",
            "Applied the refactor. The answer is: clean dataclass.",
        ])
        assert sess.current_phase == PHASE_DONE
        assert sess.step_count() >= 3
        assert any("answer is" in s.observation for s in sess.scratchpad)

    def test_deepen_path_uses_70b(self):
        sess = iterative_plan("Prove subtle theorem", max_steps=6)
        _run_to_done(sess, [
            "Fourier symmetry over L2 Hilbert space. The problem is ambiguous.",
            "Looked at the proof. The boundary case is incomplete. More analysis is needed.",
            "After careful analysis, the edge cases are resolved.",
        ])
        phases = [s.phase for s in sess.scratchpad]
        assert PHASE_DEEPEN in phases
        # The DEEPEN step must use 70B regardless of tool affinity.
        deepen_step = next(s for s in sess.scratchpad if s.phase == PHASE_DEEPEN)
        assert deepen_step.head_label == HEAD_70B

    def test_max_steps_caps_execution(self):
        sess = iterative_plan("Complex task", max_steps=2)
        _run_to_done(sess, ["Need to think about this forever."])
        assert sess.step_count() == 2
        assert sess.current_phase == PHASE_DONE

    def test_synthesize_phase_immediately_dones(self):
        sess = iterative_plan("Simple task", max_steps=6)
        ip = IterativePlanner()
        step = ip.next_step(sess)
        # Force into synthesize manually
        sess.current_phase = PHASE_SYNTHESIZE
        step = ip.next_step(sess)
        ip.observe(sess, step, "Final answer.")
        assert sess.done()

    def test_done_false_initially(self):
        sess = iterative_plan("Anything", max_steps=6)
        assert not sess.done()
        assert sess.current_phase == PHASE_TRIAGE
        assert sess.step_count() == 0

    def test_accumulated_text_contains_all_observations(self):
        sess = iterative_plan("Multi-step", max_steps=6)
        _run_to_done(sess, ["step one", "step two", "final."])
        text = sess.accumulated_text()
        assert "step one" in text
        assert "step two" in text
        assert "final." in text
        assert "via loom" in text  # head label appears

    def test_to_dict_serializable(self):
        import json
        sess = iterative_plan("Anything", max_steps=6)
        _run_to_done(sess, ["observation one."])
        d = sess.to_dict()
        json.dumps(d)  # must be JSON-serializable

    def test_default_phase_progression(self):
        """If no keywords trigger, the phases advance by default."""
        ip = IterativePlanner()
        sess = iterative_plan("Anything", max_steps=6)
        # Force progression through phases by feeding neutral observations
        for _ in range(6):
            if sess.done():
                break
            step = ip.next_step(sess)
            ip.observe(sess, step, "neutral observation")
        # Default progression: TRIAGE -> INVESTIGATE -> EXECUTE -> SYNTHESIZE
        # -> DONE. That's 4 steps then done().
        assert sess.done()
        assert sess.step_count() == 4
        phases = [s.phase for s in sess.scratchpad]
        assert phases == [PHASE_TRIAGE, PHASE_INVESTIGATE,
                          PHASE_EXECUTE, PHASE_SYNTHESIZE]


# ---------------------------------------------------------------------------
# Tool + head selectors
# ---------------------------------------------------------------------------
class TestToolSelector:
    def test_selects_drill_for_bore_keyword(self):
        from loom.clothos.planner import PromptSignals
        ip = IterativePlanner()
        sig = ip.analyzer.analyze("bore into this layer")
        tools = ip.tool_selector.select(sig, "bore into this layer")
        assert any(t.name == "drill" for t in tools)

    def test_default_tool_per_intent(self):
        from loom.clothos.planner import PromptSignals
        sig = PromptSignals(intent="hardware")
        ts = ToolSelector()
        tools = ts.select(sig, "")
        assert any(t.name == "hardware_accelerate_status" for t in tools)

    def test_no_tools_for_unknown_intent(self):
        from loom.clothos.planner import PromptSignals
        sig = PromptSignals(intent="ops")
        ts = ToolSelector()
        tools = ts.select(sig, "")
        # ops has no default tool in the table
        assert tools == []


class TestHeadSelector:
    def test_explicit_overrides(self):
        from loom.clothos.planner import PromptSignals
        hs = HeadSelector()
        sig = PromptSignals(explicit_70b=True)
        assert hs.select(sig, []) == HEAD_70B
        sig = PromptSignals(explicit_cloud=True)
        assert hs.select(sig, []) == "gemini-flash"

    def test_tool_affinity_overrides_default(self):
        from loom.clothos.planner import PromptSignals
        hs = HeadSelector()
        sig = PromptSignals(intent="code")
        # Hammer affinity is sovereign, but coder is also viable. Test with
        # a tool whose head is clearly different from default.
        tools = [ToolCall(name="wrench", args={}, reason="test")]
        assert hs.select(sig, tools) == HEAD_CODER  # wrench → coder

    def test_complexity_escalates(self):
        from loom.clothos.planner import PromptSignals
        hs = HeadSelector()
        sig = PromptSignals(complexity="exhaustive")
        assert hs.select(sig, []) == HEAD_70B


# ---------------------------------------------------------------------------
# Analyzers
# ---------------------------------------------------------------------------
class TestPromptAnalyzer:
    def test_estimated_tokens_includes_history(self):
        a = PromptAnalyzer()
        history = [{"role": "user", "content": "x" * 400}]
        sig = a.analyze("hi", history=history)
        assert sig.estimated_tokens >= 100  # 400/4 + tiny prompt

    def test_keywords_tracked(self):
        a = PromptAnalyzer()
        sig = a.analyze("drill through this layer")
        assert any("drill" in k for k in sig.matched_keywords)

    def test_complexity_by_word_count(self):
        a = PromptAnalyzer()
        sig_short = a.analyze("one two three four five")
        sig_mid = a.analyze(" ".join(["word"] * 100))
        sig_long = a.analyze(" ".join(["word"] * 300))
        assert sig_short.complexity == "moderate"
        assert sig_mid.complexity == "deep"
        assert sig_long.complexity == "exhaustive"


if __name__ == "__main__":
    import sys
    sys.exit(pytest.main([__file__, "-q"]))
