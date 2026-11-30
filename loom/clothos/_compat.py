"""
Backward-compatibility facade for ``loom.clothos`` (`loom/clothos/_compat.py`).
================================================================================

The ``loom.clothos`` package was reorganized into sub-packages (``kernel``,
``sdk``, ``agent``, ``runtime``, ``art``, ``text``, ``riscv``, ``boot``,
``personas``, ``distributed``, ``cybersecurity``, ``drivers``).  This module
restores the historical (flat) public surface via *lazy* attribute lookups so
that existing code paths like ``from loom.clothos import ClothFS`` continue to
work without entering the eager-import cascade that surfaced circular-import
issues across sub-packages.

Prefer importing from the canonical sub-package paths in new code.
"""
from __future__ import annotations

import importlib
import warnings as _warnings
from typing import Any, Dict


# (public symbol) -> (canonical module path)
_LAZY: Dict[str, str] = {
    # ----- bridge / wisdom -----
    "MoltbookAgentRegistration": "loom.clothos.agent.moltbook_bridge",
    "SubmoltSignal": "loom.clothos.agent.moltbook_bridge",
    "ArchitecturalHypothesis": "loom.clothos.agent.moltbook_bridge",
    "MoltbookWisdomBridge": "loom.clothos.agent.moltbook_bridge",
    # ----- kernel -----
    "ClothOSStateSnapshot": "loom.clothos.kernel.kernel",
    "ClothOSKernel": "loom.clothos.kernel.kernel",
    "ShapeShiftEngine": "loom.clothos.kernel.shapeshift",
    "shape_shift": "loom.clothos.kernel.shapeshift",
    "StretchTensor": "loom.clothos.kernel.shapeshift",
    "TunnelingAperture": "loom.clothos.kernel.shapeshift",
    "MorphedTensor": "loom.clothos.kernel.shapeshift",
    "WindowsSymbiosisManager": "loom.clothos.kernel.windows_symbiosis",
    "get_windows_symbiosis_manager": "loom.clothos.kernel.windows_symbiosis",
    "SymbiosisStage": "loom.clothos.kernel.windows_symbiosis",
    "RosettaStoneEngine": "loom.clothos.kernel.rosetta",
    "get_rosetta_stone": "loom.clothos.kernel.rosetta",
    "RosettaTranslatedCommand": "loom.clothos.kernel.rosetta",
    "SandboxVirtualizationEngine": "loom.clothos.kernel.sandbox_virtualizer",
    "get_sandbox_virtualizer": "loom.clothos.kernel.sandbox_virtualizer",
    "VirtualSandboxEnvironment": "loom.clothos.kernel.sandbox_virtualizer",
    "ExperimentResult": "loom.clothos.kernel.sandbox_virtualizer",
    "ClothFS": "loom.clothos.kernel.fs",
    "cloth_fs": "loom.clothos.kernel.fs",
    "Inode": "loom.clothos.kernel.fs",
    "InodeType": "loom.clothos.kernel.fs",
    "FileDescriptor": "loom.clothos.kernel.fs",
    "ClothOSProcessManager": "loom.clothos.kernel.process_manager",
    "get_process_manager": "loom.clothos.kernel.process_manager",
    "ProcessControlBlock": "loom.clothos.kernel.process_manager",
    "ProcessState": "loom.clothos.kernel.process_manager",
    "PriorityRing": "loom.clothos.kernel.process_manager",
    "Signal": "loom.clothos.kernel.process_manager",
    "ClothOSShell": "loom.clothos.kernel.shell",
    "get_clothos_shell": "loom.clothos.kernel.shell",
    "ShellResult": "loom.clothos.kernel.shell",
    "HardwareAbstractionLayer": "loom.clothos.kernel.hal",
    "get_hal": "loom.clothos.kernel.hal",
    "HardwareProfile": "loom.clothos.kernel.hal",
    "PlatformTarget": "loom.clothos.kernel.hal",
    "AcceleratorBackend": "loom.clothos.kernel.hal",
    # ----- riscv -----
    "RISCVMigrationManager": "loom.clothos.riscv.migration",
    "get_riscv_migration": "loom.clothos.riscv.migration",
    "RISCVVectorKernelGenerator": "loom.clothos.riscv.migration",
    "TargetBoard": "loom.clothos.riscv.migration",
    "RISCVExtension": "loom.clothos.riscv.migration",
    "RISCVMemoryMap": "loom.clothos.riscv.migration",
    "RiscvTpuHardwareEmulator": "loom.clothos.riscv.tpu_emulator",
    "get_riscv_tpu_emulator": "loom.clothos.riscv.tpu_emulator",
    # ----- sdk -----
    "ring": "loom.clothos.sdk.sdk",
    "energy_budget": "loom.clothos.sdk.sdk",
    "sandbox": "loom.clothos.sdk.sdk",
    "kuramoto_sync": "loom.clothos.sdk.sdk",
    "epistemic_checkpoint": "loom.clothos.sdk.sdk",
    "clothos": "loom.clothos.sdk.sdk",
    "ClothOSClient": "loom.clothos.sdk.sdk",
    "ThermodynamicBudgetExceeded": "loom.clothos.sdk.sdk",
    "P0": "loom.clothos.sdk.sdk",
    "P1": "loom.clothos.sdk.sdk",
    "P2": "loom.clothos.sdk.sdk",
    "P3": "loom.clothos.sdk.sdk",
    "P4": "loom.clothos.sdk.sdk",
    "P5": "loom.clothos.sdk.sdk",
    # ----- biomolecular / schema / vaccine / thought / agi -----
    # Files below are not in the migration plan and therefore remain at the
    # legacy root location; their canonical import path is the original
    # ``loom.clothos.<x>`` namespace.
    "get_biomolecular_engine": "loom.clothos.biomolecular_engine",
    "MasterBiomolecularEngine": "loom.clothos.biomolecular_engine",
    "SymbiosisBiosphere": "loom.clothos.biomolecular_engine",
    "BiologicalImmuneSystem": "loom.clothos.biomolecular_engine",
    "EvolutionaryEnvironmentSimulator": "loom.clothos.biomolecular_engine",
    "EvolutionaryEventType": "loom.clothos.biomolecular_engine",
    "AnimalArchetype": "loom.clothos.biomolecular_engine",
    "ConsciousnessDegree": "loom.clothos.biomolecular_engine",
    "MachineEvolutionNexus": "loom.clothos.biomolecular_engine",
    "get_consciousness_schema_engine": "loom.clothos.agent.psychology",
    "ConsciousnessSchemaEngine": "loom.clothos.agent.psychology",
    "AttentionSchemaState": "loom.clothos.agent.psychology",
    "AttentionFocusType": "loom.clothos.agent.psychology",
    "GlobalWorkspaceSnapshot": "loom.clothos.agent.psychology",
    "ConsciousnessTraceRecord": "loom.clothos.agent.psychology",
    "get_inoculation_engine": "loom.clothos.prophylactic_vaccine",
    "InoculationEngine": "loom.clothos.prophylactic_vaccine",
    "ZeroDiseaseGuard": "loom.clothos.prophylactic_vaccine",
    "ProphylacticVaccine": "loom.clothos.prophylactic_vaccine",
    "VaccinePlatform": "loom.clothos.prophylactic_vaccine",
    "PathologicalTrait": "loom.clothos.prophylactic_vaccine",
    "get_thought_stream_engine": "loom.clothos.agent.thought_stream",
    "VerboseThoughtStreamEngine": "loom.clothos.agent.thought_stream",
    "VerboseThoughtSpan": "loom.clothos.agent.thought_stream",
    "ThoughtStage": "loom.clothos.agent.thought_stream",
    # ----- workspace / progenetic / polymorphic_radix -----
    "WorkspaceCurator": "loom.clothos.workspace_curator",
    "workspace_curator": "loom.clothos.workspace_curator",
    "ProgeneticAgent": "loom.clothos.agent.progenetic",
    "get_progenetic_agent": "loom.clothos.agent.progenetic",
    "HardwareAllocationPlan": "loom.clothos.agent.progenetic",
    "PolymorphicRadixEngine": "loom.clothos.polymorphic_radix",
    "get_polymorphic_radix_engine": "loom.clothos.polymorphic_radix",
    "RadixMode": "loom.clothos.polymorphic_radix",
    "RadixRecommendation": "loom.clothos.polymorphic_radix",
    "ClothosUmbrellaAGI": "loom.clothos.agent.agi",
    "get_clothos_agi": "loom.clothos.agent.agi",
    "UmbrellaComputeState": "loom.clothos.agent.agi",
    "CognitiveContemplation": "loom.clothos.agent.agi",
}


_loaded: Dict[str, Any] = {}


def resolve(name: str) -> Any:
    """Return ``name`` from the canonical location, caching after first load."""
    if name in _loaded:
        return _loaded[name]
    canonical = _LAZY.get(name)
    if canonical is None:
        raise AttributeError(f"module 'loom.clothos' has no attribute {name!r}")
    mod = importlib.import_module(canonical)
    obj = getattr(mod, name)
    _loaded[name] = obj
    return obj


def canonical_path(name: str) -> str:
    """Return the canonical module path that holds ``name``."""
    canonical = _LAZY.get(name)
    if canonical is None:
        raise AttributeError(name)
    return canonical


__all__ = sorted(_LAZY.keys())
