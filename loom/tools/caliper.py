# Copyright (c) 2026 Najmos Sakib. All rights reserved.
# Proprietary and confidential. Commercial distribution prohibited.
#
# Part of Pillar 1 & 2: FABRIC / CLOTHOS / LOOM PRECISION TOOLCHAIN.
"""
Caliper Gauge — Precision Metrology, Error Margins, Entropy & Purity Gauging.

Mechanics:
- Micro-tolerance vernier measuring down to epsilon bounds (1e-5).
- Computes L2, Linf, MAE, RMSE, and cosine divergence between candidate models and ground truth.
- Measures normalized Shannon routing entropy to ensure crisp deterministic QCT execution.
- Audits outbound text for emails, external IPs, SSNs, Luhn-validated cards, API keys, PEM keys, and JWTs.
"""

from __future__ import annotations

import logging
import math
import re
import threading
from typing import Any, Dict, List, Sequence
import numpy as np

logger = logging.getLogger("loom.tools.caliper")

_SECRET_PATTERNS: Dict[str, re.Pattern[str]] = {
    "api_key": re.compile(r"\b(?:sk-(?:proj-|ant-|live_|test_)?[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b"),
    "pem_key": re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----"),
    "jwt": re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
    "ssn": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
}
_CARD_CANDIDATE = re.compile(r"\b(?:\d[ -]*?){13,19}\b")


def _luhn_valid(digits: str) -> bool:
    if not (13 <= len(digits) <= 19) or not digits.isdigit():
        return False
    total = 0
    for idx, ch in enumerate(reversed(digits)):
        d = ord(ch) - 48
        if idx % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


class CaliperGauge:
    """Thread-safe precision metrology gauge for mathematical tolerances, entropy, and purity."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.measurements_count: int = 0

    def measure_error_margin(
        self, candidate: Sequence[float], target: Sequence[float], epsilon: float = 1e-4
    ) -> Dict[str, Any]:
        """Measure exact mathematical tolerances (L2, Linf, MAE, RMSE, cosine) against ground truth."""
        if epsilon < 0:
            raise ValueError("epsilon must be non-negative")
        c = np.asarray(candidate, dtype=np.float64).ravel()
        t = np.asarray(target, dtype=np.float64).ravel()
        if c.size == 0 or t.size == 0:
            raise ValueError("candidate and target must be non-empty")
        if c.shape != t.shape:
            raise ValueError(f"shape mismatch: candidate={c.shape} vs target={t.shape}")

        with self._lock:
            self.measurements_count += 1

        diff = c - t
        l2_delta = float(np.linalg.norm(diff))
        linf_delta = float(np.max(np.abs(diff)))
        mae = float(np.mean(np.abs(diff)))
        rmse = float(np.sqrt(np.mean(diff ** 2)))
        denom = float(np.linalg.norm(c) * np.linalg.norm(t))
        cosine_sim = float(np.dot(c, t) / denom) if denom > 0.0 else 0.0

        within_tolerance = (l2_delta <= epsilon) and (linf_delta <= epsilon)
        return {
            "l2_distance": round(l2_delta, 6),
            "linf_max_deviation": round(linf_delta, 6),
            "mae": round(mae, 6),
            "rmse": round(rmse, 6),
            "cosine_similarity": round(cosine_sim, 6),
            "epsilon_threshold": epsilon,
            "within_tolerance": within_tolerance,
            "metrology_grade": "VERIFIED_MICRON" if within_tolerance else "REJECTED_TOLERANCE_EXCEEDED",
        }

    def gauge_routing_entropy(self, probabilities: Sequence[float]) -> Dict[str, Any]:
        """Gauge Shannon entropy H = -sum(p * log2(p)) and normalized entropy in [0, 1]."""
        raw = [float(p) for p in probabilities]
        if any(p < 0.0 for p in raw):
            raise ValueError("probabilities must be non-negative")

        with self._lock:
            self.measurements_count += 1

        probs = [p for p in raw if p > 0.0]
        total = sum(probs)
        if total <= 0.0:
            return {
                "entropy_bits": 0.0,
                "normalized_entropy": 0.0,
                "decision_grade": "DETERMINISTIC",
                "requires_torque_escalation": False,
            }

        normalized = [p / total for p in probs]
        entropy = -sum(p * math.log2(p) for p in normalized)
        max_entropy = math.log2(len(raw)) if len(raw) > 1 else 1.0
        norm_ent = min(1.0, entropy / max_entropy) if max_entropy > 0.0 else 0.0

        grade = (
            "CRISP_DETERMINISTIC"
            if entropy < 0.5
            else ("MODERATE_SUPERPOSITION" if entropy < 1.2 else "DIFFUSE_AMBIGUOUS")
        )
        return {
            "entropy_bits": round(entropy, 4),
            "normalized_entropy": round(norm_ent, 4),
            "decision_grade": grade,
            "requires_torque_escalation": entropy > 1.2,
        }

    def verify_pii_purity(self, text: str) -> Dict[str, Any]:
        """Verify zero un-scrubbed emails, external IPs, SSNs, Luhn cards, API keys, PEM keys, or JWTs."""
        with self._lock:
            self.measurements_count += 1

        email_pattern = r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"
        ip_pattern = r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b"

        leaked_emails = re.findall(email_pattern, text)
        leaked_ips = [
            ip for ip in re.findall(ip_pattern, text)
            if not ip.startswith("127.") and not ip.startswith("192.168.") and not ip.startswith("10.")
        ]

        leaked_categories: Dict[str, int] = {}
        if leaked_emails:
            leaked_categories["email"] = len(leaked_emails)
        if leaked_ips:
            leaked_categories["external_ip"] = len(leaked_ips)

        secrets_count = 0
        for tag, pat in _SECRET_PATTERNS.items():
            hits = pat.findall(text)
            if hits:
                leaked_categories[tag] = len(hits)
                secrets_count += len(hits)

        card_hits = 0
        for cand in _CARD_CANDIDATE.findall(text):
            digits = "".join(ch for ch in cand if ch.isdigit())
            if _luhn_valid(digits):
                card_hits += 1
        if card_hits:
            leaked_categories["payment_card"] = card_hits
            secrets_count += card_hits

        is_pure = len(leaked_emails) == 0 and len(leaked_ips) == 0 and secrets_count == 0
        return {
            "is_pure": is_pure,
            "leaked_emails_count": len(leaked_emails),
            "leaked_external_ips_count": len(leaked_ips),
            "leaked_secrets_count": secrets_count,
            "leaked_categories": leaked_categories,
            "purity_verdict": "PASSED_ZERO_TRUST" if is_pure else "TAINTED_LEAK_DETECTED",
        }

    def get_status(self) -> Dict[str, Any]:
        with self._lock:
            return {"measurements_count": self.measurements_count}
