"""Planner-driven dispatch: iteratively drive the iterative planner,
mount heads, invoke tools, and feed observations back into the planner
so it can adjust as needed.

This is the runtime that turns :mod:`loom.clothos.planner` from a pure
library into a working loop. Existing dispatch paths (auto/bicameral/manual)
remain available — this module adds :func:`dispatch_with_planner` which is
the new default.

Usage from agent loop::

    from loom.clothos.agent.planner_dispatch import dispatch_with_planner
    reply = dispatch_with_planner(
        messages=[{"role": "user", "content": "..."}],
        prompt_hint="...",
        tools=self.tools,            # ToolRegistry
        max_steps=6,
    )

Each iteration:
    1. Planner picks (head_label, tool_calls[]) for current phase
    2. Head is mounted via ModelHead.mount(head_label)
    3. Tool calls (if any) are invoked via tools.execute(name, **args)
    4. Optional head query is run with the accumulated scratchpad as context
    5. Observation is fed to IterativePlanner.observe()
    6. Loop continues until planner marks DONE or max_steps reached
"""
from __future__ import annotations

import json
import logging
import time
from typing import Any, Callable, Dict, List, Optional, Sequence

from loom.clothos.planner import (
    IterativePlanner, PlanSession, PlanStep,
    PHASE_TRIAGE, PHASE_INVESTIGATE, PHASE_EXECUTE,
    PHASE_DEEPEN, PHASE_SYNTHESIZE, PHASE_DONE,
    iterative_plan,
)

logger = logging.getLogger("loom.clothos.agent.planner_dispatch")


# ---------------------------------------------------------------------------
# Tool argument defaults. Each tool knows how to derive args from a prompt.
# Keep this tiny — the planner is in charge of *which* tool, the dispatcher
# fills in a reasonable default for *how*.
# ---------------------------------------------------------------------------
ToolArgsBuilder = Callable[[str, str], Dict[str, Any]]


def _default_args_drill(prompt: str, _user_msg: str) -> Dict[str, Any]:
    return {"depth_layer": "L0", "probe_target": prompt[:512]}


def _default_args_wrench(prompt: str, _user_msg: str) -> Dict[str, Any]:
    return {
        "action": "clamp_schema",
        "schema_name": "DynamicSchema",
        "raw_data": {"prompt": prompt},
    }


def _default_args_hammer(prompt: str, _user_msg: str) -> Dict[str, Any]:
    return {"action": "forge", "target": prompt[:512], "kinetic_energy": 1.0}


def _default_args_lathe(prompt: str, _user_msg: str) -> Dict[str, Any]:
    # The agent's local lathe takes a single vector arg; we pass the prompt
    # tokens as a coarse proxy.
    return {"action": "orthogonalize", "vector_or_matrix": prompt[:512].split()}


def _default_args_ratchet(prompt: str, _user_msg: str) -> Dict[str, Any]:
    return {
        "action": "cement",
        "theorem_or_invariant": prompt[:256],
        "evidence": "",
    }


def _default_args_chisel(prompt: str, _user_msg: str) -> Dict[str, Any]:
    return {"action": "prune_ast", "code_or_prompt": prompt, "target_node": ""}


def _default_args_caliper(prompt: str, _user_msg: str) -> Dict[str, Any]:
    # measure divergence of one text against itself — a sanity gauge.
    return {"candidate": prompt[:512], "target": prompt[:512], "epsilon": 1e-6}


def _default_args_vise(_prompt: str, _user_msg: str) -> Dict[str, Any]:
    return {"action": "clamp", "resource_id": "scratchpad", "timeout_s": 30.0}


def _default_args_tap_die(_prompt: str, _user_msg: str) -> Dict[str, Any]:
    return {"action": "cut_tap", "protocol": "tcp", "port_or_descriptor": "0"}


def _default_args_winch(prompt: str, _user_msg: str) -> Dict[str, Any]:
    return {
        "action": "hoist",
        "workload_name": prompt[:128],
        "payload": {"prompt": prompt[:512]},
        "target_accelerator": "auto",
    }


def _default_args_torque_security(_prompt: str, _user_msg: str) -> Dict[str, Any]:
    return {"action": "vault_status"}


def _default_args_tpu_matmul(_prompt: str, _user_msg: str) -> Dict[str, Any]:
    return {"matrix_dim": 16, "cycles": 1, "instruction": "matmul"}


def _default_args_epistemic_audit(prompt: str, _user_msg: str) -> Dict[str, Any]:
    return {"claim": prompt[:512]}


def _default_args_weave_thought(prompt: str, _user_msg: str) -> Dict[str, Any]:
    return {"goal": prompt[:1024]}


def _default_args_search_internet(prompt: str, _user_msg: str) -> Dict[str, Any]:
    return {"query": prompt[:512]}


def _default_args_code_interpreter(prompt: str, _user_msg: str) -> Dict[str, Any]:
    return {"prompt": prompt[:512]}


def _default_args_nexus_formal_verify(prompt: str, _user_msg: str) -> Dict[str, Any]:
    return {"claim": prompt[:512]}


def _default_args_nexus_typemetric_sync(prompt: str, _user_msg: str) -> Dict[str, Any]:
    return {"phase_vector": prompt[:512]}


def _default_args_nexus_ujit_eval(prompt: str, _user_msg: str) -> Dict[str, Any]:
    return {"pseudocode": prompt[:512]}


def _default_args_codebase_analyze_entire(prompt: str, _user_msg: str) -> Dict[str, Any]:
    return {"target_dir": ".", "deep_ast": True, "focus": prompt[:256]}


def _default_args_code_genetics_evolve(prompt: str, _user_msg: str) -> Dict[str, Any]:
    return {"goal": prompt[:512]}


# Map tool name -> arg builder. Tools not in this map get {} and rely on
# the registry handler's defaults.
TOOL_ARG_BUILDERS: Dict[str, ToolArgsBuilder] = {
    "drill":                       _default_args_drill,
    "wrench":                      _default_args_wrench,
    "hammer":                      _default_args_hammer,
    "lathe":                       _default_args_lathe,
    "ratchet":                     _default_args_ratchet,
    "chisel":                      _default_args_chisel,
    "caliper":                     _default_args_caliper,
    "vise":                        _default_args_vise,
    "tap_die":                     _default_args_tap_die,
    "winch":                       _default_args_winch,
    "torque_security":             _default_args_torque_security,
    "tpu_matmul":                  _default_args_tpu_matmul,
    "epistemic_audit":             _default_args_epistemic_audit,
    "weave_thought":               _default_args_weave_thought,
    "search_internet":             _default_args_search_internet,
    "code_interpreter":            _default_args_code_interpreter,
    "nexus_formal_verify":         _default_args_nexus_formal_verify,
    "nexus_typemetric_sync":       _default_args_nexus_typemetric_sync,
    "nexus_ujit_eval":             _default_args_nexus_ujit_eval,
    "codebase_analyze_entire":     _default_args_codebase_analyze_entire,
    "code_genetics_evolve":        _default_args_code_genetics_evolve,
}


# ---------------------------------------------------------------------------
# Step runner — invokes tools and (optionally) the head for one step.
# ---------------------------------------------------------------------------
class StepRunner:
    """Execute one PlanStep and capture an observation string."""

    def __init__(self,
                 tool_registry: Any,
                 head_query: Optional[Callable[[str, List[Dict[str, str]]],
                                                Optional[str]]] = None,
                 *,
                 query_on_phases: Optional[Sequence[str]] = None,
                 max_tool_chars: int = 1200) -> None:
        """
        Args:
            tool_registry: Object with .execute(name, **kwargs) -> dict.
            head_query: Callable(head_label, messages) -> reply.
                         If None, head is mounted but not queried (tool-only).
            query_on_phases: Phases in which to also query the head, in
                              addition to running tools. Default: SYNTHESIZE
                              only (i.e. only synthesize step queries head).
                              Set to None to never query, or pass a list of
                              phase names to override.
            max_tool_chars: Truncate tool observations longer than this
                             when feeding back as the observation.
        """
        self.tool_registry = tool_registry
        self.head_query = head_query
        self.query_on_phases = (
            list(query_on_phases) if query_on_phases is not None
            else [PHASE_SYNTHESIZE]
        )
        self.max_tool_chars = max_tool_chars

    def run(self, sess: PlanSession, step: PlanStep,
            messages: Sequence[Dict[str, str]]) -> str:
        """Execute one step and return the observation string."""
        start = time.time()
        observation_parts: List[str] = []

        # 1. Run any selected tools
        for tool_call in step.tool_calls:
            tool_obs = self._invoke_tool(tool_call, step)
            observation_parts.append(tool_obs)

        # 2. Optionally query the head with the accumulated context
        if self.head_query is not None and step.phase in self.query_on_phases:
            head_obs = self._query_head(step, messages)
            if head_obs:
                observation_parts.append(head_obs)

        elapsed_ms = int((time.time() - start) * 1000)
        step.elapsed_ms = elapsed_ms
        return "\n\n".join(p for p in observation_parts if p)

    def _invoke_tool(self, tool_call, step: PlanStep) -> str:
        # The agent loop passes messages[-1] as the "current user message"
        user_msg = ""
        try:
            # Build a best-effort user msg for arg derivation
            user_msg = (tool_call.args.get("prompt")
                        or tool_call.args.get("claim")
                        or tool_call.args.get("target")
                        or "")
        except Exception:  # noqa: BLE001
            pass

        builder = TOOL_ARG_BUILDERS.get(tool_call.name)
        if builder:
            args = builder(_arg_prompt_for(step), user_msg)
        else:
            args = dict(tool_call.args)

        try:
            result = self.tool_registry.execute(tool_call.name, **args)
        except Exception as e:  # noqa: BLE001
            logger.warning(f"tool {tool_call.name} failed: {e}")
            return f"[tool {tool_call.name}] failed: {e}"

        text = _coerce_to_text(result)
        if len(text) > self.max_tool_chars:
            text = text[: self.max_tool_chars] + "..."
        return f"[tool {tool_call.name} @ {step.phase}]\n{text}"

    def _query_head(self, step: PlanStep,
                    messages: Sequence[Dict[str, str]]) -> str:
        # Lazy import to avoid hard dependency at module load
        from loom.clothos.agent.cli import ModelHead  # type: ignore

        try:
            head = ModelHead.mount(step.head_label)
        except Exception as e:  # noqa: BLE001
            logger.warning(f"mount {step.head_label} failed: {e}")
            return f"[head {step.head_label}] mount failed: {e}"

        # Build a richer message that includes the accumulated scratchpad
        scratchpad = ""
        for i, s in enumerate(step.tool_calls and [] or [], 1):
            pass  # placeholder; we use sess.scratchpad below
        if hasattr(self, "_sess_ref"):
            sess_ref = self._sess_ref()
            if sess_ref:
                scratchpad = sess_ref.accumulated_text()

        head_messages = list(messages) + [
            {"role": "system",
             "content": (
                 f"You are operating in plan step {step.index} "
                 f"(phase={step.phase}). The planner has already gathered:\n"
                 f"{scratchpad or '(no prior observations)'}\n\n"
                 f"Continue based on this evidence. Reply concisely."
             )},
        ]
        try:
            reply = head.query(head_messages, timeout=None, needed=True)
        except Exception as e:  # noqa: BLE001
            logger.warning(f"head query failed: {e}")
            return f"[head {step.head_label}] query failed: {e}"

        if not reply:
            return ""
        if len(reply) > self.max_tool_chars:
            reply = reply[: self.max_tool_chars] + "..."
        return f"[head {step.head_label} @ {step.phase}]\n{reply}"


def _arg_prompt_for(step: PlanStep) -> str:
    """Best-effort prompt-ish string from the tool call args."""
    for key in ("prompt", "claim", "target", "goal", "query"):
        v = step.tool_calls[0].args.get(key) if step.tool_calls else None
        if v:
            return str(v)
    return ""


def _coerce_to_text(result: Any) -> str:
    if isinstance(result, str):
        return result
    if isinstance(result, dict):
        # Surface the most informative fields first.
        for k in ("output", "result", "answer", "text", "reply"):
            if k in result:
                v = result[k]
                if isinstance(v, str):
                    return v
                return json.dumps(v, indent=2, default=str)[:1500]
        return json.dumps(result, indent=2, default=str)[:1500]
    if isinstance(result, (list, tuple)):
        return json.dumps(list(result), indent=2, default=str)[:1500]
    return str(result)


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------
def dispatch_with_planner(
    messages: List[Dict[str, str]],
    prompt_hint: str = "",
    *,
    tools: Any,
    max_steps: int = 6,
    available_heads: Optional[Sequence[str]] = None,
    head_query: Optional[Callable[[str, List[Dict[str, str]]],
                                   Optional[str]]] = None,
    on_step: Optional[Callable[[PlanStep, str], None]] = None,
) -> Optional[str]:
    """Drive an iterative plan and return the accumulated completion.

    Args:
        messages: Chat history passed to the head when queried.
        prompt_hint: The user's prompt (used for analysis + tool args).
        tools: Object with .execute(name, **kwargs) -> dict.
        max_steps: Maximum number of plan iterations.
        available_heads: Optional list of head labels currently online.
        head_query: Optional callable (head_label, messages) -> reply. If
                     None, only tools are invoked (head is mounted but not
                     queried). Used when wired into the full agent loop.
        on_step: Optional callback invoked after each step with the step
                 and its observation string. Useful for telemetry/UI.

    Returns:
        The accumulated completion text, or None if nothing was produced.
    """
    prompt = prompt_hint or (messages[-1].get("content", "")
                             if messages else "")
    history = messages[:-1] if messages else []

    ip = IterativePlanner()
    sess = iterative_plan(
        prompt=prompt,
        history=history,
        max_steps=max_steps,
        available_heads=available_heads,
    )

    runner = StepRunner(tool_registry=tools, head_query=head_query)
    runner._sess_ref = lambda: sess  # for head scratchpad context

    last_observation = ""
    while not sess.done():
        step = ip.next_step(sess)
        observation = runner.run(sess, step, messages)
        ip.observe(sess, step, observation)
        if observation:
            last_observation = observation
        if on_step:
            try:
                on_step(step, observation)
            except Exception as e:  # noqa: BLE001
                logger.warning(f"on_step callback failed: {e}")

    # Prefer the synthesize step's observation; fall back to last.
    synth_steps = [s for s in sess.scratchpad if s.phase == PHASE_SYNTHESIZE]
    if synth_steps and synth_steps[-1].observation:
        return synth_steps[-1].observation
    return last_observation or sess.accumulated_text() or None
