# Copyright (c) 2026 Najmos Sakib. All rights reserved.
# Proprietary and confidential. Commercial distribution prohibited.
"""
ClothOS Native Universal JIT Kernel Engine (`loom/clothos/ujit_engine.py`).

Provides sub-millisecond JIT kernel compilation and bare-metal machine code execution
for ClothOS distributed workloads, Kuramoto oscillator synchronization, and P2P grid arbitrage.

JIT attribution: this engine builds on JIT work by ShawSumma
(https://github.com/ShawSumma/jitlib, https://github.com/FastVM/minivm).
See CREDITS.md.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Optional

# Optional universal-jit bindings: LOOM_UJIT_PATH wins, then the historical
# development checkout, then $LOOM_HOME/universal-jit.
from loom.security import loom_home


def _ujit_path() -> Optional[Path]:
    candidates = [
        os.environ.get("LOOM_UJIT_PATH", ""),
        str(Path.home() / "Documents" / "universal-jit" / "bindings" / "python"),
        str(loom_home() / "universal-jit"),
    ]
    for raw in candidates:
        if raw and Path(raw).is_dir():
            return Path(raw)
    return None


UJIT_PATH = _ujit_path()
if UJIT_PATH and str(UJIT_PATH) not in sys.path:
    sys.path.insert(0, str(UJIT_PATH))

try:
    import ujit
except ImportError:  # optional compiled dependency
    ujit = None


class ClothOSJITKernelEngine:
    """
    Manages bare-metal compiled kernels for ClothOS nodes.
    Bypasses bytecode and interpreter overhead by compiling algorithmic pseudocode
    directly into executable machine pages on host silicon.
    """

    _instance: Optional["ClothOSJITKernelEngine"] = None

    @classmethod
    def get_instance(cls) -> "ClothOSJITKernelEngine":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        if ujit is None:
            raise RuntimeError(
                "universal-jit bindings are not installed; set LOOM_UJIT_PATH to their directory"
            )
        self.ctx = ujit.Context()
        self._compiled_kernels: Dict[str, Callable] = {}
        self._init_standard_clothos_kernels()

    def _init_standard_clothos_kernels(self):
        """Pre-compiles standard high-frequency ClothOS kernels."""
        # 1. P2P Grid Energy Arbitrage Kernel
        self.compile_kernel("grid_arbitrage", """
        fn grid_arbitrage(power_kw: int, tariff: int, peak_flag: int) -> int {
            let cost = power_kw * tariff
            if peak_flag == 1 {
                # Night-time off-peak discount (65%)
                return (cost * 65) / 100
            } else {
                # Daytime peak broker rate (115%)
                return (cost * 115) / 100
            }
        }
        """)

        # 2. Kuramoto Oscillator Coupling Kernel
        self.compile_kernel("kuramoto_phase_step", """
        fn kuramoto_phase_step(phase: int, natural_freq: int, coupling_k: int, sin_delta: int) -> int {
            let influence = (coupling_k * sin_delta) / 100
            let next_phase = phase + natural_freq + influence
            # Wrap within 3072 dozenal rotational phase units (2pi = 3072)
            if next_phase >= 3072 {
                return next_phase % 3072
            } else {
                return next_phase
            }
        }
        """)

        # 3. Balanced Ternary Dot Product Step
        self.compile_kernel("ternary_mac", """
        fn ternary_mac(acc: int, weight: int, input_val: int) -> int {
            # weight in {-1, 0, 1}
            if weight == 1 {
                return acc + input_val
            } else {
                if weight == -1 {
                    return acc - input_val
                } else {
                    return acc
                }
            }
        }
        """)

    def compile_kernel(self, kernel_name: str, pseudocode: str) -> Callable:
        """Compiles a pseudocode definition into a bare-metal callable."""
        self.ctx.compile(pseudocode)
        fn = self.ctx.get_fn(kernel_name)
        self._compiled_kernels[kernel_name] = fn
        return fn

    def dispatch(self, kernel_name: str, *args: int) -> int:
        """Executes a compiled native kernel with given integer arguments."""
        if kernel_name not in self._compiled_kernels:
            raise KeyError(f"ClothOS kernel '{kernel_name}' not registered.")
        return self._compiled_kernels[kernel_name](*args)

    def list_kernels(self) -> Dict[str, str]:
        """Returns all pre-compiled native kernels resident in memory."""
        return {k: "Native x86-64 Machine Code" for k in self._compiled_kernels.keys()}


class _UnavailableJIT:
    """Lazy placeholder that keeps optional JIT bindings out of import time."""

    def __getattr__(self, name: str):
        raise RuntimeError(
            "universal-jit bindings are not installed; set LOOM_UJIT_PATH to their directory"
        )


# Global singleton instance, created only when the optional bindings exist.
clothos_jit = ClothOSJITKernelEngine.get_instance() if ujit is not None else _UnavailableJIT()
