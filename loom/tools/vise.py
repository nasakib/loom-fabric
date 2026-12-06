# Copyright (c) 2026 Najmos Sakib. All rights reserved.
# Proprietary and confidential. Commercial distribution prohibited.
#
# Part of Pillar 1 & 2: FABRIC / CLOTHOS / LOOM PRECISION TOOLCHAIN.
"""
Vise Lock — Per-Resource Atomic Workholding, Immutable Snapshots & PMP Register Calculation.
"""

from __future__ import annotations

from contextlib import contextmanager
import logging
import threading
import time
from types import MappingProxyType
from typing import Any, Dict, Generator

logger = logging.getLogger("loom.tools.vise")


def freeze_state(obj: Any) -> Any:
    """Recursively freeze dicts/lists into read-only MappingProxyType and tuple snapshots."""
    if isinstance(obj, dict):
        return MappingProxyType({k: freeze_state(v) for k, v in obj.items()})
    if isinstance(obj, list):
        return tuple(freeze_state(v) for v in obj)
    if isinstance(obj, set):
        return frozenset(freeze_state(v) for v in obj)
    return obj


class ViseLock:
    """Per-resource reentrant workholding vise for zero-contention concurrent locking."""

    def __init__(self) -> None:
        self._meta_lock = threading.RLock()
        self._resource_locks: Dict[str, threading.RLock] = {}
        self._held_resources: Dict[str, float] = {}
        self.clamps_executed: int = 0

    def _get_lock(self, resource_id: str) -> threading.RLock:
        with self._meta_lock:
            lock = self._resource_locks.get(resource_id)
            if lock is None:
                lock = threading.RLock()
                self._resource_locks[resource_id] = lock
            return lock

    @contextmanager
    def clamp(self, resource_id: str, timeout_sec: float = 10.0) -> Generator[None, None, None]:
        """Acquire a per-resource reentrant lock cleanly without blocking unrelated resources."""
        lock = self._get_lock(resource_id)
        acquired = lock.acquire(timeout=timeout_sec)
        if not acquired:
            raise TimeoutError(f"Vise failed to clamp '{resource_id}' within {timeout_sec}s.")
        try:
            with self._meta_lock:
                self._held_resources[resource_id] = time.time()
                self.clamps_executed += 1
            yield
        finally:
            with self._meta_lock:
                self._held_resources.pop(resource_id, None)
            lock.release()

    def lock_pmp_napot(self, base_addr: int = 0x80000000, size_bytes: int = 0x10000000) -> Dict[str, Any]:
        """Compute exact RISC-V Privileged Spec NAPOT pmpcfg0 / pmpaddr register values (simulation model)."""
        if size_bytes < 8 or (size_bytes & (size_bytes - 1)) != 0:
            raise ValueError("size_bytes must be a power of 2 >= 8")
        if base_addr < 0 or (base_addr % size_bytes) != 0:
            raise ValueError("base_addr must be naturally aligned to size_bytes")

        napot_pmpaddr = (base_addr >> 2) | ((size_bytes >> 3) - 1)
        return {
            "pmp_csr": "pmpcfg0 (CSR 0x3A0)",
            "pmpcfg_byte": "0x9D",
            "napot_pmpaddr_hex": hex(napot_pmpaddr),
            "base_address": hex(base_addr),
            "size_bytes": size_bytes,
            "permissions": "NAPOT_L_R_X (Read+Exec Only, Write Disabled)",
            "clamped": True,
            "simulated": True,
        }

    def get_status(self) -> Dict[str, Any]:
        with self._meta_lock:
            return {
                "clamps_executed": self.clamps_executed,
                "currently_held": list(self._held_resources.keys()),
            }
