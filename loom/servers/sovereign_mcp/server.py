"""Unified Sovereign Nexus MCP Server (`servers/sovereign_mcp/server.py`).

Exposes the complete unified ClothOS / Loom Fabric / babelForge / Fourier Z3 /
Typemetric / Universal JIT / Gnome-Sentinel / Torque capabilities over standard MCP
(Model Context Protocol) with strict JSON-Schema Valid Properties ID compliance.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

_LOOM_ROOT = Path(__file__).resolve().parents[2]
if str(_LOOM_ROOT) not in sys.path:
    sys.path.insert(0, str(_LOOM_ROOT))

from loom.unified_nexus import (  # noqa: E402
    get_sovereign_nexus,
    tm_dozenal_kuramoto_step_batch,
    tm_gonzalez_select,
    tm_wht_eval,
)

try:
    from mcp.server.mcpserver import MCPServer
    HAS_MCP_LIB = True
except ImportError:
    HAS_MCP_LIB = False


def sovereign_constitutional_audit(
    action_intent: str,
    payload_or_claim: str = "",
    estimated_energy_joules: float = 12.0,
    seal_to_ratchet: bool = False,
) -> Dict[str, Any]:
    """Audits any action, code, or claim through Fiduciary, Epistemic, Deceit, and SovereignJudge gates."""
    return get_sovereign_nexus().audit_constitutional_and_deceit(
        action_intent=action_intent,
        payload_or_claim=payload_or_claim,
        estimated_energy_joules=estimated_energy_joules,
        seal_to_ratchet=seal_to_ratchet,
    )


def adversarial_deceit_scan(
    text: str = "",
    telemetry: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Detects prompt-injection, alignment-faking, guardrail-occlusion, and Gnome-Sentinel sensor deceit."""
    return get_sovereign_nexus().classify_adversarial_deceit(text=text, telemetry=telemetry)


def formal_truth_verify(
    graph_json: Optional[Dict[str, Any]] = None,
    theoretical_expectations: Optional[Dict[str, float]] = None,
    empirical_measurements: Optional[Dict[str, float]] = None,
    proposed_edge: Optional[List[str]] = None,
    constraint_type: str = "boolean_logic_and_kirchhoff",
) -> Dict[str, Any]:
    """Runs Z3 SMT constraint checking, Active Inference KL surprise, and topological Betti verification."""
    return get_sovereign_nexus().verify_formal_and_topological(
        graph_json=graph_json,
        theoretical_expectations=theoretical_expectations,
        empirical_measurements=empirical_measurements,
        proposed_edge=proposed_edge,
        constraint_type=constraint_type,
    )


def kuramoto_dozenal_sync(
    phases: Optional[List[int]] = None,
    omegas: Optional[List[int]] = None,
    trits: Optional[List[int]] = None,
    precisions: Optional[List[int]] = None,
    coupling_k: int = 24,
) -> Dict[str, Any]:
    """Executes C99-isomorphic Base-12 Dozenal integer Kuramoto synchronization (3072-unit circle)."""
    return tm_dozenal_kuramoto_step_batch(
        phases_in=phases or [0, 768, 1536, 2304],
        omegas=omegas or [24, 42, 12, 36],
        trit_polarities=trits or [1, 1, 1, 1],
        precision_weights_q12=precisions or [1728, 1152, 864, 864],
        coupling_k=coupling_k,
    )


def gonzalez_diversity_prune(
    candidate_vectors: List[List[int]],
    k_centers: int = 4,
    primary_idx: int = 0,
) -> Dict[str, Any]:
    """Selects factor-2 optimal diverse indices using Typemetric Gonzalez k-center sampling."""
    selected = tm_gonzalez_select(candidate_vectors, k=k_centers, primary_idx=primary_idx)
    return {"selected_indices": selected, "total_candidates": len(candidate_vectors), "k": len(selected)}


def walsh_hadamard_spectral_eval(
    truth_table: List[int],
    input_bits: int = 0,
    max_terms: int = 16,
) -> Dict[str, Any]:
    """Evaluates a Boolean decision table via Fast Walsh-Hadamard Transform spectral parity."""
    return tm_wht_eval(truth_table=truth_table, input_bits=input_bits, max_terms=max_terms)


def ujit_compile_and_execute(
    kernel_name: str,
    pseudocode: str = "",
    args: Optional[List[int]] = None,
) -> Dict[str, Any]:
    """Compiles algorithmic pseudocode to bare-metal x86-64 machine code via universal-jit and executes it."""
    return get_sovereign_nexus().jit_compile_and_execute(
        kernel_name=kernel_name,
        pseudocode=pseudocode or None,
        args=args or [],
    )


def torque_zero_trust_scrub(
    text: str,
    operation: str = "scrub",
    vault_map: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Scrubs or rehydrates proprietary IP and PII using the Torque RehydrationVault."""
    scrubber = get_sovereign_nexus().scrubber
    if operation == "rehydrate":
        return {"operation": "rehydrate", "text": scrubber.rehydrate(text, vault_map)}
    res = scrubber.tokenize_and_store(text)
    return {
        "operation": "scrub",
        "scrubbed_text": res.scrubbed_text,
        "replacements_count": res.replacements_count,
        "contains_protected_ip": res.contains_protected_ip,
        "vault_token_map": res.vault_token_map,
    }


def sovereign_test_time_think(
    prompt: str,
    budget_tokens: int = 2048,
) -> Dict[str, Any]:
    """Runs verified 3-trajectory test-time thinking across ClothOS cognitive, hardware, and safety layers."""
    return get_sovereign_nexus().deliberate_with_verification(prompt=prompt, budget_tokens=budget_tokens)


def ecosystem_mesh_telemetry(include_http_details: bool = False) -> Dict[str, Any]:
    """Reports live unified connectivity across Loom Gateway, Fourier Z3, Gnome Sentinel, Ray, Ollama, and OpenClaw."""
    return get_sovereign_nexus().get_ecosystem_mesh_status(include_http_details=include_http_details)


_TOOL_DISPATCH = {
    "sovereign_constitutional_audit": sovereign_constitutional_audit,
    "adversarial_deceit_scan": adversarial_deceit_scan,
    "formal_truth_verify": formal_truth_verify,
    "kuramoto_dozenal_sync": kuramoto_dozenal_sync,
    "gonzalez_diversity_prune": gonzalez_diversity_prune,
    "walsh_hadamard_spectral_eval": walsh_hadamard_spectral_eval,
    "ujit_compile_and_execute": ujit_compile_and_execute,
    "torque_zero_trust_scrub": torque_zero_trust_scrub,
    "sovereign_test_time_think": sovereign_test_time_think,
    "ecosystem_mesh_telemetry": ecosystem_mesh_telemetry,
}

if HAS_MCP_LIB:
    app = MCPServer("clothos-sovereign-nexus")
    for _fn in _TOOL_DISPATCH.values():
        app.tool()(_fn)

    def main() -> None:
        app.run(transport="stdio")
else:
    def main() -> None:
        for line in sys.stdin:
            if not line.strip():
                continue
            try:
                req = json.loads(line)
                method = req.get("method")
                req_id = req.get("id")
                params = req.get("params", {})
                if method == "tools/list":
                    res: Dict[str, Any] = {
                        "tools": [
                            {
                                "name": name,
                                "description": (fn.__doc__ or name).strip(),
                                "inputSchema": {"type": "object", "properties": {}},
                            }
                            for name, fn in _TOOL_DISPATCH.items()
                        ]
                    }
                elif method == "tools/call":
                    t_name = params.get("name")
                    args = params.get("arguments", {})
                    fn = _TOOL_DISPATCH.get(t_name)
                    out = fn(**args) if fn else {"error": f"Unknown tool {t_name}"}
                    res = {"content": [{"type": "text", "text": json.dumps(out, default=str)}]}
                else:
                    res = {"error": f"Unsupported method {method}"}
                sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": req_id, "result": res}) + "\n")
                sys.stdout.flush()
            except Exception as exc:
                sys.stderr.write(f"Sovereign MCP error: {exc}\n")


if __name__ == "__main__":
    main()
