"""Prompt-driven planner: analyze the user's prompt, then select (model + tools).

The architecture is::

    prompt  -->  PromptAnalyzer  -->  PromptSignals
                                            │
                            ┌───────────────┼────────────────┐
                            ▼               ▼                ▼
                       ToolSelector    HeadSelector     ReasoningTrace
                            │               │
                            └───────┬───────┘
                                    ▼
                            ExecutionPlan
                          (head_label, tools[],
                           tool_args, reasoning)

This replaces the older "prompt-keyword -> suggest-tools" half-router with a
real plan. The Loom *tool vocabulary* (drill, wrench, hammer, lathe, chisel,
ratchet, caliper, vise, winch, tap_die, tpu_matmul, epistemic_audit,
weave_thought) is preserved as the *label* of what the planner selected,
surfaced in UI/logs.

For work that needs more than one step, use :class:`IterativePlanner`. Each
step observes the previous step's output and re-plans — swapping the head
or the tools as the picture becomes clearer. The completion *builds up*
across steps rather than arriving all at once.

Backward-compatible: :func:`ModelRouter.resolve_head_for_prompt` and
:func:`ModelRouter.dispatch_query` continue to work; the planner is layered
on top so dispatch becomes ``plan -> mount head -> invoke tools -> answer``.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

# ---------------------------------------------------------------------------
# Head labels (canonical — match ModelHead labels)
# ---------------------------------------------------------------------------
HEAD_FAST = "loom-sovereign-fast"           # 7B — low-latency triage
HEAD_CODER = "loom-coder"                   # Qwen2.5-Coder 7B — code/skills
HEAD_SOVEREIGN = "loom-sovereign"           # 32B — primary sovereign workhorse
HEAD_70B = "loom-sovereign-70b"             # 70B — flagship epistemic
HEAD_CLUSTER_GPU = "cluster-gpu"            # 8002 — cross-GPU worker
HEAD_ANTHROPIC = "clothos-anthropic"        # 8087 — anthropic drop-in
HEAD_GEMINI = "gemini-flash"                # cloud overflow only

DEFAULT_HEAD = HEAD_SOVEREIGN


# ---------------------------------------------------------------------------
# Tool → head affinity. Each tool knows which head *it* wants active.
# Higher priority tools override lower priority in head selection.
# ---------------------------------------------------------------------------
TOOL_HEAD_AFFINITY: Dict[str, str] = {
    # High-order epistemic (70B)
    "drill": HEAD_70B,
    "lathe": HEAD_70B,
    "epistemic_audit": HEAD_70B,
    "nexus_formal_verify": HEAD_70B,
    "nexus_typemetric_sync": HEAD_70B,

    # Heavy lifting (32B sovereign)
    "hammer": HEAD_SOVEREIGN,
    "weave_thought": HEAD_SOVEREIGN,
    "ratchet": HEAD_SOVEREIGN,
    "nexus_ujit_eval": HEAD_SOVEREIGN,
    "code_interpreter": HEAD_SOVEREIGN,
    "agentic_execute_loop": HEAD_SOVEREIGN,
    "task_delegate": HEAD_SOVEREIGN,

    # Precise schema/code (coder)
    "wrench": HEAD_CODER,
    "tap_die": HEAD_CODER,
    "chisel": HEAD_CODER,
    "code_genetics_evolve": HEAD_CODER,
    "codebase_analyze_entire": HEAD_CODER,

    # Cluster / hardware
    "winch": HEAD_CLUSTER_GPU,
    "hardware_engage_rx580": HEAD_CLUSTER_GPU,
    "hardware_accelerate_status": HEAD_CLUSTER_GPU,

    # Latency-sensitive (fast)
    "vise": HEAD_FAST,
    "torque_security": HEAD_FAST,
    "search_internet": HEAD_FAST,
    "fetch_webpage": HEAD_FAST,
    "pinned_memory_status": HEAD_FAST,
    "secure_vram_scrub": HEAD_FAST,
}


# ---------------------------------------------------------------------------
# Tool salience table — which loom tools map to which prompt keywords.
# Mirrors and supersedes the "Dynamic Tool Salience Pre-Flight Recommender"
# in clothos/agent/cli.py.
# ---------------------------------------------------------------------------
TOOL_KEYWORDS: List[Tuple[str, Sequence[str]]] = [
    ("caliper",            ("measure", "divergence", "tolerance", "epsilon",
                             "entropy", "metrology", "kl", "shannon")),
    ("chisel",             ("chisel", "prune", "ablate", "compact", "bloat",
                             "ast node", "trim")),
    ("drill",              ("drill", "bore", "layer", "strata", "csr",
                             "register", "deep-probe", "deep probe",
                             "interpretability")),
    ("hammer",             ("hammer", "forge", "impulse", "deadlock",
                             "kinetic", "breakthrough")),
    ("lathe",              ("lathe", "orthogonal", "svd", "manifold",
                             "balance vectors", "qr decomposition")),
    ("ratchet",            ("ratchet", "cement", "monotonic", "invariant",
                             "proof", "checkpoint", "no regression")),
    ("tap_die",            ("tap", "die", "abi", "socket thread",
                             "binary descriptor", "zeromq", "sse")),
    ("vise",               ("vise", "clamp", "lock", "atomic hold",
                             "immobilize")),
    ("winch",              ("winch", "hoist", "offload",
                             "mechanical advantage", "accelerate to gpu")),
    ("wrench",             ("wrench", "schema", "rigid", "tighten",
                             "pydantic", "frozen", "joint")),
    ("tpu_matmul",         ("tpu", "systolic", "matmul", "matrix multiply",
                             "mxu", "landauer")),
    ("epistemic_audit",    ("bullshit", "rubbish", "epistemic", "audit claim",
                             "audit physics", "thermodynamic",
                             "rubbish score")),
    ("weave_thought",      ("weave", "tapestry", "clothos", "warp", "weft",
                             "all projects", "mesh")),
    ("search_internet",    ("search", "google", "web", "find online",
                             "latest", "recent news")),
    ("code_interpreter",   ("calculate", "compute", "plot", "graph",
                             "python repl")),
    ("nexus_formal_verify", ("z3", "kirchhoff", "verify graph",
                              "formal verify", "topological", "wht")),
    ("nexus_ujit_eval",    ("ujit", "pseudocode", "jit kernel",
                            "grid arbitrage", "ternary mac")),
    ("codebase_analyze_entire", ("analyze codebase", "scan repo",
                                  "codebase overview")),
]


# Head-affinity keywords (used when no tool matches)
HEAD_KEYWORDS: List[Tuple[str, Sequence[str]]] = [
    (HEAD_70B,          ("70b", "llama 70b", "sovereign 70b", "flagship",
                         "symplectic", "kuramoto", "active dissipative",
                         "hopfield", "nsdr", "occipital",
                         "vaccinology sovereignty")),
    (HEAD_CODER,        ("write code", "refactor", "syntax error",
                         "fix code", "compile", "skill", "unit test",
                         "implement algorithm", "function signature",
                         "code review")),
    (HEAD_CLUSTER_GPU,  ("rtx 3060", "rx 580", "cluster gpu", "cluster-gpu",
                         "openclaw", "ray cluster", "vulkan",
                         "tensor split", "ggml")),
    (HEAD_FAST,         ("ping", "hello", "hi", "hey", "who are you",
                         "are you there", "quick check", "status check",
                         "fast check")),
    (HEAD_ANTHROPIC,    ("anthropic", "claude", "sovereign nexus",
                         "extended thinking", "/v1/messages", ":8087")),
    (HEAD_GEMINI,       ("gemini", "use google", "google cloud",
                         "cloud llm", "cloud api")),
]


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------
@dataclass
class PromptSignals:
    """Structured read of the user's prompt."""
    intent: str = "general"            # one of: code, math, reasoning, ops,
                                       #   knowledge, art, hardware, security
    complexity: str = "moderate"       # brief | moderate | deep | exhaustive
    estimated_tokens: int = 0
    is_greeting: bool = False
    explicit_cloud: bool = False
    explicit_anthropic: bool = False
    explicit_70b: bool = False
    context_overflow: bool = False     # >30k tokens → Gemini
    matched_keywords: List[str] = field(default_factory=list)


@dataclass
class ToolCall:
    """A single tool invocation the planner has selected."""
    name: str
    args: Dict[str, object] = field(default_factory=dict)
    reason: str = ""

    def to_dict(self) -> Dict[str, object]:
        return {"name": self.name, "args": self.args, "reason": self.reason}


@dataclass
class ExecutionPlan:
    """The full plan: which head, which tools, why."""
    head_label: str
    tools: List[ToolCall]
    reasoning: str
    signals: PromptSignals

    def tool_names(self) -> List[str]:
        return [t.name for t in self.tools]

    def to_dict(self) -> Dict[str, object]:
        return {
            "head": self.head_label,
            "tools": [t.to_dict() for t in self.tools],
            "reasoning": self.reasoning,
            "signals": {
                "intent": self.signals.intent,
                "complexity": self.signals.complexity,
                "estimated_tokens": self.signals.estimated_tokens,
                "is_greeting": self.signals.is_greeting,
                "explicit_cloud": self.signals.explicit_cloud,
                "explicit_anthropic": self.signals.explicit_anthropic,
                "explicit_70b": self.signals.explicit_70b,
                "context_overflow": self.signals.context_overflow,
                "matched_keywords": list(self.signals.matched_keywords),
            },
        }


# ---------------------------------------------------------------------------
# Prompt analyzer
# ---------------------------------------------------------------------------
_GREETINGS = {"ping", "hello", "hi", "hey", "yo", "sup", "are you there",
              "who are you", "test", "test 1 2 3"}
_INTENT_KEYWORDS: List[Tuple[str, Sequence[str]]] = [
    ("code",        ("code", "function", "class", "refactor", "compile",
                     "syntax", "import", "def ", "async", "return",
                     "bug", "traceback")),
    ("math",        ("prove", "theorem", "lemma", "integral", "derivative",
                     "matrix", "eigen", "tensor", "fourier", "symplectic")),
    ("reasoning",   ("why", "explain", "analyze", "compare", "evaluate",
                     "trade-off", "tradeoff", "reason about")),
    ("ops",         ("deploy", "restart", "install", "configure",
                     "rollback", "kubectl", "docker", "powershell")),
    ("knowledge",   ("what is", "who is", "when did", "where is",
                     "history of", "summarize")),
    ("art",         ("draw", "render", "compose", "song", "image",
                     "sketch", "artwork")),
    ("hardware",    ("gpu", "cpu", "vulkan", "cuda", "tpu", "rocm",
                     "tensor split", "ggml", "metal", "driver")),
    ("security",    ("auth", "token", "rotate", "vault", "permission",
                     "rbac", "air-gap", "air gap")),
]


class PromptAnalyzer:
    """Reads a prompt + optional history and produces PromptSignals."""

    def analyze(self, prompt: str,
                history: Optional[Sequence[Dict[str, str]]] = None) -> PromptSignals:
        p = (prompt or "").strip()
        p_lower = p.lower()
        words = p_lower.split()
        total_chars = len(p) + sum(
            len(m.get("content", "")) for m in (history or [])
        )
        est_tokens = total_chars // 4

        sig = PromptSignals(estimated_tokens=est_tokens)

        # Greeting detection: exact match only. Short prompts that aren't in
        # the greeting set (e.g. "Tricky physics question") still get
        # processed normally.
        if p_lower in _GREETINGS:
            sig.is_greeting = True
            sig.complexity = "brief"

        # Complexity by word count
        if len(words) > 200:
            sig.complexity = "exhaustive"
        elif len(words) > 60:
            sig.complexity = "deep"
        elif len(words) > 4 and sig.complexity != "brief":
            sig.complexity = "moderate"

        # Explicit flags
        if any(w in p_lower for w in ("gemini", "google cloud", "cloud llm",
                                       "cloud api", "use google")):
            sig.explicit_cloud = True
        if any(w in p_lower for w in ("anthropic", "claude", ":8087",
                                       "/v1/messages")):
            sig.explicit_anthropic = True
        if any(w in p_lower for w in ("70b", "sovereign 70b", "flagship")):
            sig.explicit_70b = True
        if est_tokens > 30_000:
            sig.context_overflow = True

        # Intent
        for intent, kws in _INTENT_KEYWORDS:
            if any(w in p_lower for w in kws):
                sig.intent = intent
                break

        # Track which keywords fired (for explainability)
        all_kws: List[str] = []
        for tool, kws in TOOL_KEYWORDS:
            for w in kws:
                if w in p_lower:
                    all_kws.append(f"{tool}:{w}")
                    break
        for head, kws in HEAD_KEYWORDS:
            for w in kws:
                if w in p_lower:
                    all_kws.append(f"head:{head}:{w}")
                    break
        sig.matched_keywords = all_kws

        return sig


# ---------------------------------------------------------------------------
# Tool selector
# ---------------------------------------------------------------------------
class ToolSelector:
    """Turns PromptSignals into a deduplicated, prioritized list of ToolCall."""

    def select(self, signals: PromptSignals,
               prompt: str) -> List[ToolCall]:
        p_lower = (prompt or "").lower()
        calls: List[ToolCall] = []
        seen: set = set()

        # 1. Tool salience
        for tool, kws in TOOL_KEYWORDS:
            hit = next((w for w in kws if w in p_lower), None)
            if hit and tool not in seen:
                calls.append(ToolCall(
                    name=tool,
                    args={},
                    reason=f"prompt keyword '{hit}'",
                ))
                seen.add(tool)

        # 2. Default tool per intent (if nothing matched yet)
        if not calls:
            intent_tool = {
                "code":       "codebase_analyze_entire",
                "math":       "nexus_formal_verify",
                "reasoning":  "epistemic_audit",
                "ops":        None,                # no tool — just chat
                "knowledge":  "search_internet",
                "art":        None,
                "hardware":   "hardware_accelerate_status",
                "security":   "torque_security",
                "general":    None,
            }.get(signals.intent)
            if intent_tool and intent_tool not in seen:
                calls.append(ToolCall(
                    name=intent_tool,
                    args={},
                    reason=f"default for intent '{signals.intent}'",
                ))
                seen.add(intent_tool)

        return calls


# ---------------------------------------------------------------------------
# Head selector
# ---------------------------------------------------------------------------
class HeadSelector:
    """Picks the head label based on signals + the tools already chosen."""

    def select(self, signals: PromptSignals,
               tool_calls: Sequence[ToolCall]) -> str:
        # 0. Explicit overrides
        if signals.context_overflow or signals.explicit_cloud:
            return HEAD_GEMINI
        if signals.explicit_anthropic:
            return HEAD_ANTHROPIC
        if signals.explicit_70b:
            return HEAD_70B

        # 1. Head-keyword hits (explicit prompt-level preferences)
        # Build prompt text from tool reasons for keyword scan
        prompt_blob = " ".join(
            t.reason for t in tool_calls
        )
        for head, kws in HEAD_KEYWORDS:
            if any(w in prompt_blob.lower() for w in kws):
                return head

        # 2. Tool→head affinity. The most "specialized" tool wins.
        # Tools earlier in TOOL_HEAD_AFFINITY have priority if multiple tools
        # map to different heads.
        affinity_order: List[Tuple[str, str]] = list(TOOL_HEAD_AFFINITY.items())
        # Sort by priority bucket: 70B > 32B > coder > cluster > fast
        priority = {
            HEAD_70B: 5, HEAD_SOVEREIGN: 4, HEAD_CODER: 3,
            HEAD_CLUSTER_GPU: 2, HEAD_FAST: 1,
        }
        affinity_order.sort(
            key=lambda kv: -priority.get(kv[1], 0)
        )
        for tool_name, head_label in affinity_order:
            if any(t.name == tool_name for t in tool_calls):
                return head_label

        # 3. Greeting → fast
        if signals.is_greeting:
            return HEAD_FAST

        # 4. Default
        if signals.complexity == "exhaustive":
            return HEAD_70B
        if signals.complexity == "deep":
            return HEAD_SOVEREIGN
        if signals.complexity == "brief":
            return HEAD_FAST
        return DEFAULT_HEAD


# ---------------------------------------------------------------------------
# Planner (public entry point)
# ---------------------------------------------------------------------------
class Planner:
    """Top-level orchestrator. ``plan(prompt, history) -> ExecutionPlan``."""

    def __init__(self) -> None:
        self.analyzer = PromptAnalyzer()
        self.tool_selector = ToolSelector()
        self.head_selector = HeadSelector()

    def plan(self, prompt: str,
             history: Optional[Sequence[Dict[str, str]]] = None,
             *, available_heads: Optional[Sequence[str]] = None
             ) -> ExecutionPlan:
        signals = self.analyzer.analyze(prompt, history=history)
        tools = self.tool_selector.select(signals, prompt)
        head_label = self.head_selector.select(signals, tools)

        # Optionally downgrade if head isn't available
        if available_heads is not None and head_label not in available_heads:
            fallback = self._nearest_available(head_label, available_heads)
            if fallback is not None:
                head_label = fallback

        reasoning = self._build_reasoning(signals, tools, head_label)
        return ExecutionPlan(
            head_label=head_label,
            tools=tools,
            reasoning=reasoning,
            signals=signals,
        )

    @staticmethod
    def _nearest_available(requested: str,
                            available: Sequence[str]) -> Optional[str]:
        """Pick the closest available head in the priority order."""
        order = [HEAD_70B, HEAD_SOVEREIGN, HEAD_CODER,
                 HEAD_CLUSTER_GPU, HEAD_FAST,
                 HEAD_ANTHROPIC, HEAD_GEMINI]
        if requested in available:
            return requested
        # Try requested first, then walk priority from there
        if requested in order:
            start = order.index(requested)
            for h in order[start:] + order[:start]:
                if h in available:
                    return h
        # Anything
        return next(iter(available), None)

    @staticmethod
    def _build_reasoning(signals: PromptSignals,
                         tools: Sequence[ToolCall],
                         head_label: str) -> str:
        parts: List[str] = []
        parts.append(
            f"intent={signals.intent} complexity={signals.complexity} "
            f"~{signals.estimated_tokens}tok"
        )
        if signals.is_greeting:
            parts.append("greeting")
        if signals.explicit_cloud:
            parts.append("explicit-cloud")
        if signals.explicit_anthropic:
            parts.append("explicit-anthropic")
        if signals.explicit_70b:
            parts.append("explicit-70b")
        if signals.context_overflow:
            parts.append("context-overflow")
        if tools:
            parts.append("tools=" + ",".join(t.name for t in tools))
        parts.append(f"→ {head_label}")
        return " | ".join(parts)


# ---------------------------------------------------------------------------
# Convenience functions
# ---------------------------------------------------------------------------
_default_planner = Planner()


def plan_prompt(prompt: str,
                history: Optional[Sequence[Dict[str, str]]] = None,
                *,
                available_heads: Optional[Sequence[str]] = None
                ) -> ExecutionPlan:
    """One-shot plan: ``prompt -> ExecutionPlan``."""
    return _default_planner.plan(prompt, history=history,
                                available_heads=available_heads)


# ---------------------------------------------------------------------------
# Iterative planner — re-plans after each step so the completion builds up.
# ---------------------------------------------------------------------------
# Phase state machine. Each phase picks a default head + tool mix; the
# Planner can override based on observations.
PHASE_TRIAGE = "triage"          # Fast head: what kind of problem is this?
PHASE_INVESTIGATE = "investigate"  # Coder/32B: gather facts via tools
PHASE_EXECUTE = "execute"          # 32B: run heavy operations
PHASE_DEEPEN = "deepen"            # 70B: escalate on hidden complexity
PHASE_SYNTHESIZE = "synthesize"    # 32B: compose final answer
PHASE_DONE = "done"                # return accumulated completion


# Keywords that signal "go deeper" after observing a tool result.
DEEPEN_KEYWORDS = (
    "ambiguous", "unclear", "conflict", "contradict", "needs deeper",
    "more analysis", "complex", "requires", "depends on", "subtle",
    "edge case", "incomplete", "missing context",
)
# Keywords that signal "we have enough — synthesize".
SYNTHESIZE_KEYWORDS = (
    "clear", "sufficient", "ready", "complete data", "have enough",
    "answer is", "the solution is", "final", "summary",
)
# Keywords that signal "use the coder head" after observations.
CODE_FOLLOWUP_KEYWORDS = (
    "function", "class", "import", "syntax", "refactor", "compile",
    "traceback", "exception", "module", "package", "test",
)


@dataclass
class PlanStep:
    """A single step in the iterative plan."""
    index: int
    phase: str
    head_label: str
    tool_calls: List[ToolCall]
    reasoning: str
    observation: str = ""             # tool/head result captured here
    elapsed_ms: int = 0


@dataclass
class PlanSession:
    """Stateful iterative planner. Builds up the completion across steps."""
    prompt: str
    history: List[Dict[str, str]] = field(default_factory=list)
    scratchpad: List[PlanStep] = field(default_factory=list)
    max_steps: int = 6
    current_phase: str = PHASE_TRIAGE
    available_heads: Optional[Sequence[str]] = None

    # --- derived state --------------------------------------------------
    def step_count(self) -> int:
        return len(self.scratchpad)

    def done(self) -> bool:
        return (self.current_phase == PHASE_DONE
                or self.step_count() >= self.max_steps)

    def accumulated_text(self) -> str:
        """Concatenate observations from all completed steps."""
        parts = []
        for i, s in enumerate(self.scratchpad, 1):
            tag = f"[step {i}/{s.phase} via {s.head_label}]"
            obs = (s.observation or "").strip()
            if obs:
                parts.append(f"{tag}\n{obs}")
        return "\n\n".join(parts)

    def to_dict(self) -> Dict[str, object]:
        return {
            "prompt": self.prompt,
            "phase": self.current_phase,
            "steps": [
                {
                    "index": s.index,
                    "phase": s.phase,
                    "head": s.head_label,
                    "tools": [t.to_dict() for t in s.tool_calls],
                    "reasoning": s.reasoning,
                    "observation_chars": len(s.observation or ""),
                    "elapsed_ms": s.elapsed_ms,
                }
                for s in self.scratchpad
            ],
            "accumulated_chars": sum(len(s.observation or "")
                                      for s in self.scratchpad),
        }


class IterativePlanner:
    """Re-plans after each step. The completion builds up across steps.

    Usage::

        sess = PlanSession(prompt="...", history=[...], max_steps=6)
        ip = IterativePlanner()
        while not sess.done():
            step = ip.next_step(sess)
            observation = run(step)         # mount head, call tools
            ip.observe(sess, step, observation)
        answer = sess.accumulated_text()
    """

    def __init__(self) -> None:
        self.analyzer = PromptAnalyzer()
        self.tool_selector = ToolSelector()
        self.head_selector = HeadSelector()

    # -- producing the next step ---------------------------------------
    def next_step(self, sess: PlanSession) -> PlanStep:
        signals = self._signals_with_history(sess)
        tools = self.tool_selector.select(signals, sess.prompt)
        head = self._head_for_phase(sess.current_phase, signals, tools)
        reasoning = (
            f"phase={sess.current_phase} step={sess.step_count() + 1} "
            f"intent={signals.intent} complexity={signals.complexity} "
            f"→ head={head} tools=[{','.join(t.name for t in tools) or '-'}]"
        )
        return PlanStep(
            index=sess.step_count() + 1,
            phase=sess.current_phase,
            head_label=head,
            tool_calls=tools,
            reasoning=reasoning,
        )

    # -- observing the result and adjusting ---------------------------
    def observe(self, sess: PlanSession, step: PlanStep,
                observation: str, elapsed_ms: int = 0) -> None:
        """Record the observation and transition to the next phase."""
        step.observation = observation or ""
        step.elapsed_ms = elapsed_ms
        sess.scratchpad.append(step)

        obs_lower = step.observation.lower()

        # 1. If we just synthesized, we're done.
        if step.phase == PHASE_SYNTHESIZE:
            sess.current_phase = PHASE_DONE
            return

        # 2. If max_steps reached, we're done (caller synthesizes from
        # accumulated scratchpad).
        if sess.step_count() >= sess.max_steps:
            sess.current_phase = PHASE_DONE
            return

        # 3. Decide next phase from observation. Phase-conditional so a
        # TRIAGE result mentioning "ambiguous" doesn't immediately escalate
        # to 70B — TRIAGE is supposed to find ambiguity.
        next_phase = self._decide_next_phase(step.phase, obs_lower)
        sess.current_phase = next_phase

    # -- internals ------------------------------------------------------
    def _signals_with_history(self, sess: PlanSession) -> PromptSignals:
        sig = self.analyzer.analyze(sess.prompt, sess.history)
        # Each step adds evidence; aggregate to keep signals honest.
        for step in sess.scratchpad:
            obs = (step.observation or "").lower()
            if any(k in obs for k in DEEPEN_KEYWORDS):
                sig.complexity = "deep"
            if any(k in obs for k in CODE_FOLLOWUP_KEYWORDS):
                sig.intent = "code"
            if step.phase == PHASE_DEEPEN:
                sig.complexity = "exhaustive"
        return sig

    def _head_for_phase(self, phase: str, signals: PromptSignals,
                        tool_calls: Sequence[ToolCall]) -> str:
        """Phase hint first; planner heuristics still apply."""
        phase_default = {
            PHASE_TRIAGE:     HEAD_FAST,
            PHASE_INVESTIGATE: HEAD_CODER if signals.intent == "code"
                               else HEAD_SOVEREIGN,
            PHASE_EXECUTE:    HEAD_SOVEREIGN,
            PHASE_DEEPEN:     HEAD_70B,
            PHASE_SYNTHESIZE: HEAD_SOVEREIGN,
            PHASE_DONE:       HEAD_FAST,
        }.get(phase, HEAD_SOVEREIGN)

        # Explicit signals always override (cloud, anthropic, overflow, etc.)
        if signals.context_overflow or signals.explicit_cloud:
            return HEAD_GEMINI
        if signals.explicit_anthropic:
            return HEAD_ANTHROPIC
        if signals.explicit_70b:
            return HEAD_70B

        # DEEPEN phase is committed to 70B; tool affinity cannot demote it.
        if phase == PHASE_DEEPEN:
            return HEAD_70B

        # If the tool affinity says a different head, use it.
        affinity_head = self.head_selector.select(signals, tool_calls)
        if affinity_head != HEAD_SOVEREIGN:
            return affinity_head
        return phase_default

    @staticmethod
    def _next_phase_default(current: str) -> str:
        progression = {
            PHASE_TRIAGE:     PHASE_INVESTIGATE,
            PHASE_INVESTIGATE: PHASE_EXECUTE,
            PHASE_EXECUTE:    PHASE_SYNTHESIZE,
            PHASE_DEEPEN:     PHASE_SYNTHESIZE,
            PHASE_SYNTHESIZE: PHASE_DONE,
            PHASE_DONE:       PHASE_DONE,
        }
        return progression.get(current, PHASE_SYNTHESIZE)

    @staticmethod
    def _decide_next_phase(current_phase: str, obs_lower: str) -> str:
        """Phase-conditional observation routing.

        TRIAGE is supposed to *find* ambiguity, so its observation is noisy.
        We only escalate aggressively from INVESTIGATE/EXECUTE.
        """
        has_deepen = any(k in obs_lower for k in DEEPEN_KEYWORDS)
        has_synth  = any(k in obs_lower for k in SYNTHESIZE_KEYWORDS)
        has_code   = any(k in obs_lower for k in CODE_FOLLOWUP_KEYWORDS)

        if current_phase == PHASE_TRIAGE:
            # Triage output drives initial routing.
            if has_synth and not has_deepen:
                return PHASE_SYNTHESIZE
            if has_code:
                return PHASE_INVESTIGATE
            return PHASE_INVESTIGATE  # default after triage

        if current_phase == PHASE_INVESTIGATE:
            if has_deepen:
                return PHASE_DEEPEN
            if has_synth and not has_deepen:
                return PHASE_SYNTHESIZE
            if has_code:
                return PHASE_INVESTIGATE  # refine further
            return PHASE_EXECUTE          # default: move to execution

        if current_phase == PHASE_EXECUTE:
            if has_deepen:
                return PHASE_DEEPEN
            return PHASE_SYNTHESIZE        # default: synthesize

        if current_phase == PHASE_DEEPEN:
            return PHASE_SYNTHESIZE        # always synthesize after deepening

        return PHASE_SYNTHESIZE


def iterative_plan(prompt: str,
                   history: Optional[Sequence[Dict[str, str]]] = None,
                   *,
                   max_steps: int = 6,
                   available_heads: Optional[Sequence[str]] = None
                   ) -> PlanSession:
    """Return a fresh :class:`PlanSession` ready to drive iteratively."""
    return PlanSession(
        prompt=prompt,
        history=list(history or []),
        max_steps=max_steps,
        available_heads=available_heads,
    )

