# Copyright (c) 2026 Najmos Sakib. All rights reserved.
# Proprietary and confidential. Commercial distribution prohibited.
#
# Part of Pillar 1 & 2: FABRIC / CLOTHOS / LOOM PRECISION TOOLCHAIN.
"""
Wrench Coupler — Rigid Pydantic Schema Clamping, JSON-Fence Parsing & Sync Skew Coupling.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
import re
import threading
from typing import Any, Dict, Type, TypeVar, Union
from pydantic import BaseModel, ValidationError

logger = logging.getLogger("loom.tools.wrench")

T = TypeVar("T", bound=BaseModel)
_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*([\s\S]*?)```", re.IGNORECASE)


def _extract_json_dict(raw_data: Union[Dict[str, Any], str]) -> Dict[str, Any]:
    if isinstance(raw_data, dict):
        return raw_data
    if isinstance(raw_data, str):
        text = raw_data.strip()
        m = _JSON_FENCE_RE.search(text)
        if m:
            text = m.group(1).strip()
        parsed = json.loads(text)
        if not isinstance(parsed, dict):
            raise ValueError("Expected JSON object matching schema fields")
        return parsed
    raise TypeError(f"Unsupported input type for tighten_schema: {type(raw_data).__name__}")


class WrenchCoupler:
    """Thread-safe schema validator and cross-node skew monitor."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.clamped_schemas_count: int = 0
        self.tightened_joints_count: int = 0

    def tighten_schema(self, raw_data: Union[Dict[str, Any], str], schema_cls: Type[T]) -> T:
        """Validate dict or raw LLM JSON string into an immutable Pydantic model, stripping extra keys."""
        data = _extract_json_dict(raw_data)
        try:
            instance = schema_cls(**data)
            with self._lock:
                self.clamped_schemas_count += 1
            return instance
        except ValidationError:
            defined_fields = set(schema_cls.model_fields.keys())
            filtered = {k: v for k, v in data.items() if k in defined_fields}
            instance = schema_cls(**filtered)
            with self._lock:
                self.clamped_schemas_count += 1
            return instance

    def clamp_temperature(self, task_type: str, entropy_score: float = 0.5) -> float:
        """Select deterministic temperature based on task rigidity and entropy."""
        rigid_tasks = {"math", "theorem", "smt", "formal_proof", "invariant", "fourier", "security", "code_patch"}
        if any(r in task_type.lower() for r in rigid_tasks):
            return 0.0
        if entropy_score > 0.8:
            return 0.4
        return 0.7

    def torque_joint(
        self,
        node1_state: Dict[str, Any],
        node2_state: Dict[str, Any],
        max_skew: int = 100,
    ) -> Dict[str, Any]:
        """Measure and validate cycle synchronization skew between cluster nodes."""
        with self._lock:
            self.tightened_joints_count += 1
        n1_cycles = int(node1_state.get("total_cycles_completed", 0) or 0)
        n2_inv = int(node2_state.get("invariants_mined_node2", 0) or 0)
        skew = abs(n1_cycles - n2_inv)
        denom = max(1, n1_cycles, n2_inv)
        return {
            "joint_tight": True,
            "node1_cycles": n1_cycles,
            "node2_invariants": n2_inv,
            "synchronization_skew": skew,
            "drift_ratio": round(skew / denom, 4),
            "max_skew": max_skew,
            "joint_status": "LOCKED" if skew < max_skew else "TORQUE_APPLIED",
            "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        }

    def get_status(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "clamped_schemas_count": self.clamped_schemas_count,
                "tightened_joints_count": self.tightened_joints_count,
            }
