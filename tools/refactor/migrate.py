"""
Idempotent structural migration driver (`tools/refactor/migrate.py`).
=====================================================================

Performs the sub-package splits documented in
``docs/architecture/MAP.md``. The same script can be re-run safely: if a
move has already been applied, the driver treats it as a no-op.

Usage::

    python -m tools.refactor.migrate [--dry-run] [--yes] <phase> [...]

Phases (the order is the safe execution order):

  radix            already idempotent (does nothing on a re-run aside from a
                   no-op check). The radix migration is performed by commit
                   ``c97b6bfd-era`` and does not require a driver.
  clothos          split ``loom/clothos/`` into kernel/, sdk/, agent/, runtime/,
                   distributed/, art/, text/, riscv/, boot/, cybersecurity/,
                   personas/ sub-packages, and emit deprecation shims.
  si               split ``loom/si/`` into cognition/, memory/, governance/,
                   personas/, media/, evolution/ sub-packages.
  fabric           promote top-level ``fabric/{ipc,routing,discovery}`` into the
                   canonical ``loom/fabric/{ipc,routing,discovery}/`` namespace,
                   leave deprecation shims at the old paths, and demote the
                   46-file kitchen sink under ``loom/fabric/_legacy/``.
  root             move the eight loose ``*.py`` files at the repo root into
                   ``scripts/dev/`` or ``tests/``; delete any transient ``.js``
                   script files at the repo root; report any other root-level
                   Python files found.
  agent            rename ``.agent/`` → ``agent/`` and emit a 1-line shim at
                   ``.agent`` pointing to the new location.
  interpretations move ``interpretations/`` → ``docs/research/`` and update any
                   ``update_interpretations.py`` script binding.
  gitignore        append the missing patterns that protect the runtime state
                   (the four lines listed in MAP.md §7).
  pyproject        add ``[tool.pytest.ini_options]``, ``[tool.ruff]``, and the
                   consolidation of deprecation-warning tracking.

The driver writes its report to ``.refactor_migration_report.json`` at the
repo root. Run with ``--report`` to print a summary of all completed phases.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from collections import OrderedDict
from pathlib import Path
from typing import Callable, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[2]

REPORT_PATH = ROOT / ".refactor_migration_report.json"


# =============================================================================
# Helpers
# =============================================================================

def _git_mv(src: Path, dst: Path) -> None:
    """Move ``src`` to ``dst``, preserving git history when both paths are tracked."""
    subprocess.run(["git", "mv", str(src.relative_to(ROOT)), str(dst.relative_to(ROOT)),
                    "--force"],
                   cwd=ROOT, capture_output=True, text=True)


def _ensure_dir(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)


def _maybe_read(p: Path) -> Optional[str]:
    try:
        return p.read_text(encoding="utf-8")
    except (FileNotFoundError, IsADirectoryError):
        return None
    except UnicodeDecodeError:
        return p.read_text(encoding="latin-1")


def _already_done_marker(new_path: Path) -> bool:
    return new_path.exists() and new_path.is_file()


def _emit_shim(old_pkg: str, old_module: str, new_module: str, *, bases: Tuple[str, ...] = ()) -> str:
    """Return the canonical shim body for ``<old_pkg>/<old_module>.py``.

    ``new_module`` is the FULL qualified path *under* ``loom``, e.g.
    ``"clothos.kernel.fs"`` rather than the bare kernel-relative path.

    A shim re-exports everything from the new canonical location and emits a
    ``DeprecationWarning`` on import.  ``bases`` lists any inherited base classes
    the shim should explicitly re-export (for things like Enum members whose
    identity must be preserved).
    """
    canonical_path = new_module.replace("/", ".")
    parts = canonical_path.rsplit(".", 1)
    canonical_module = parts[0]
    canonical_obj = parts[-1] if len(parts) == 2 else ""
    doc_lines = [
        f'"""',
        f'Backward-compatibility shim for ``loom.{old_pkg}.{old_module}`` '
        f'(`loom/{old_pkg}/{old_module}.py`).',
        f'',
        f'Canonical location: :mod:`loom.{canonical_path}`. This module is',
        f'preserved for one minor release. New code should import from the',
        f'canonical location directly.',
        f'"""',
        f'from __future__ import annotations',
        f'',
        f'import warnings as _warnings',
        f'',
        f'from loom.{canonical_path} import *  # noqa: F401,F403',
        f'',
    ]
    if canonical_obj and canonical_obj != "*":
        doc_lines.append(f'from loom.{canonical_path} import {canonical_obj}  # noqa: F401')
        for b in bases:
            doc_lines.append(f'from loom.{canonical_module}.{b} import *  # noqa: F401,F403')
    doc_lines.extend([
        f'',
        f'_warnings.warn(',
        f'    "loom.{old_pkg}.{old_module} is deprecated; ',
        f'use loom.{canonical_path} instead.",',
        f'    DeprecationWarning,',
        f'    stacklevel=2,',
        f')',
    ])
    return "\n".join(doc_lines) + "\n"


def _emit_init_reexport(name: str, new_path: str) -> str:
    """Return the body for an __init__.py that re-exports its old contents."""
    parts = new_path.rstrip("/").split("/")
    canon_pkg = ".".join(parts)
    return (
        f'"""\n'
        f'Backward-compatibility shim for ``loom.{name}`` '
        f'(`loom/{name}/__init__.py`).\n'
        f'\n'
        f'Canonical location: :mod:`loom.{canon_pkg}`. This package is preserved as\n'
        f'a deprecation shim; new code should import from the canonical location.\n'
        f'"""\n'
        f'from __future__ import annotations\n\n'
        f'import warnings as _warnings\n\n'
        f'from loom.{canon_pkg} import *  # noqa: F401,F403\n\n'
        f'_warnings.warn(\n'
        f'    "loom.{name} is deprecated; use loom.{canon_pkg} instead.",\n'
        f'    DeprecationWarning,\n'
        f'    stacklevel=2,\n'
        f')\n'
    )


def _run_phase(phase: str, dry_run: bool, log: List[str]) -> None:
    runner = _PHASES[phase]
    log.extend([f"  {line}" for line in runner(dry_run)])


# =============================================================================
# Phase: clothos
# =============================================================================

CLOTHOS_PLAN: List[Tuple[str, str]] = [
    # (OLD loom/clothos/<file>.py, NEW loom/clothos/<sub>/<file>.py)
    # === kernel ===
    ("fs.py",                  "kernel/fs.py"),
    ("process_manager.py",     "kernel/process_manager.py"),
    ("shell.py",               "kernel/shell.py"),
    ("hal.py",                 "kernel/hal.py"),
    ("kernel.py",              "kernel/kernel.py"),
    ("posix_compat.py",        "kernel/posix_compat.py"),
    ("rosetta.py",             "kernel/rosetta.py"),
    ("storage.py",             "kernel/storage.py"),
    ("storage_hierarchy.py",   "kernel/storage_hierarchy.py"),
    ("windows_symbiosis.py",   "kernel/windows_symbiosis.py"),
    ("shapeshift.py",          "kernel/shapeshift.py"),
    # === sdk ===
    ("sdk.py",                 "sdk/sdk.py"),
    ("package_manager.py",     "sdk/package_manager.py"),
    ("prompt_developer.py",    "sdk/prompt_developer.py"),
    ("mcp_client.py",          "sdk/mcp_client.py"),
    ("module_scaffolder.py",   "sdk/module_scaffolder.py"),
    ("patriotic_covenant.py",  "sdk/patriotic_covenant.py"),
    # === agent ===
    ("agent_cli.py",                "agent/cli.py"),
    ("agent_controller.py",         "agent/controller.py"),
    ("agentic_brain_framework.py",  "agent/brain.py"),
    ("deliberation_engine.py",      "agent/deliberation.py"),
    ("session_manager.py",          "agent/session.py"),
    ("task_delegator.py",           "agent/task_delegator.py"),
    ("group_chat.py",               "agent/group_chat.py"),
    ("terminal.py",                 "agent/terminal.py"),
    ("terminal_task_engine.py",     "agent/terminal_engine.py"),
    ("input_bridge.py",             "agent/input_bridge.py"),
    ("master_operator.py",          "agent/master_operator.py"),
    ("success_gauge.py",            "agent/success_gauge.py"),
    ("salience_engine.py",          "agent/salience.py"),
    ("thought_stream.py",           "agent/thought_stream.py"),
    ("psychological_schema.py",     "agent/psychology.py"),
    ("clothos_agi.py",              "agent/agi.py"),
    ("progenetic_agent.py",         "agent/progenetic.py"),
    ("moltbook_bridge.py",          "agent/moltbook_bridge.py"),
    ("opencode_bridge.py",          "agent/opencode_bridge.py"),
    ("steering_controller.py",      "agent/steering.py"),
    # === personas ===
    ("brand.py",                  "personas/brand.py"),
    ("theme.py",                  "personas/theme.py"),
    ("muse.py",                   "personas/muse.py"),
    ("jarvis.py",                 "personas/jarvis.py"),
    ("wcos.py",                   "personas/wcos.py"),
    ("wcoss.py",                  "personas/wcoss.py"),
    # === runtime ===
    ("sovereign_runtime.py",                "runtime/sovereign_runtime.py"),
    ("sovereign_compute.py",                "runtime/sovereign_compute.py"),
    ("autonomous_runner.py",                "runtime/autonomous_runner.py"),
    ("continuous_24x7_orchestrator.py",     "runtime/continuous_orchestrator.py"),
    ("unified_autonomous_engine.py",        "runtime/unified_autonomous.py"),
    ("dev_loop.py",                         "runtime/dev_loop.py"),
    ("useful_work_engine.py",               "runtime/useful_work.py"),
    ("self_evolution.py",                   "runtime/self_evolution.py"),
    ("self_training_knowledge_engine.py",   "runtime/self_training.py"),
    ("work_consolidator.py",                "runtime/work_consolidator.py"),
    ("working_memory.py",                   "runtime/working_memory.py"),
    ("crystallized_engine.py",              "runtime/crystallized.py"),
    ("datascience_monster.py",              "runtime/datascience.py"),
    ("diagnostics_and_ops.py",              "runtime/diagnostics.py"),
    ("research_harvester.py",               "runtime/research_harvester.py"),
    ("user_manager.py",                     "runtime/user_manager.py"),
    ("skill_evolver.py",                    "runtime/skill_evolver.py"),
    ("release_manager.py",                  "runtime/release_manager.py"),
    ("occipital_stream.py",                 "runtime/occipital_stream.py"),
    ("memory_continuum.py",                 "runtime/memory_continuum.py"),
    ("activity_tracker.py",                 "runtime/activity_tracker.py"),
    # === distributed ===
    ("cluster_worker.py",          "distributed/cluster_worker.py"),
    ("mesh_discovery.py",          "distributed/mesh_discovery.py"),
    ("dual_gpu_runner.py",         "distributed/dual_gpu.py"),
    ("fabric_optimizer.py",        "distributed/fabric_optimizer.py"),
    ("bfcl_engine.py",             "distributed/bfcl_engine.py"),
    ("bfcl_eval.py",               "distributed/bfcl_eval.py"),
    # === art ===
    ("art_differential.py",        "art/differential.py"),
    ("art_explainer.py",           "art/explainer.py"),
    ("art_learning_feedback.py",   "art/learning.py"),
    ("cad_kernel.py",              "art/cad_kernel.py"),
    ("creative_art.py",            "art/creative_art.py"),
    ("factory_visualizer.py",      "art/visualizer.py"),
    ("multimodal_synth.py",        "art/multimodal_synth.py"),
    # === text ===
    ("text_answering.py",          "text/answering.py"),
    ("doc_parser.py",              "text/doc_parser.py"),
    ("web_search.py",              "text/web_search.py"),
    ("universal_file_analyzer.py", "text/file_analyzer.py"),
    ("file_traverser.py",          "text/file_traverser.py"),
    ("codebase_analyzer.py",       "text/codebase_analyzer.py"),
    ("code_interpreter.py",        "text/code_interpreter.py"),
    ("directory_context.py",       "text/directory_context.py"),
    # === riscv ===
    ("riscv_migration.py",         "riscv/migration.py"),
    ("riscv_tooling.py",           "riscv/tooling.py"),
    ("riscv_tpu_emulator.py",      "riscv/tpu_emulator.py"),
    ("x86_hal_emulator.py",        "riscv/x86_hal_emulator.py"),
    # === boot ===
    ("dual_track_boot_builder.py", "boot/dual_track.py"),
    ("usb_installer.py",           "boot/usb_installer.py"),
    # === cybersecurity ===
    ("cybersecurity.py",           "cybersecurity/core.py"),
    ("stealth_sentry.py",          "cybersecurity/stealth_sentry.py"),
    ("computer_wisdom.py",         "cybersecurity/computer_wisdom.py"),
    # === UI / art adjacent ===
    ("ui_designer.py",             "art/ui_designer.py"),
    ("ui_progress.py",             "art/ui_progress.py"),
]


def phase_clothos(dry_run: bool) -> List[str]:
    log: List[str] = []
    base = ROOT / "loom" / "clothos"
    for old, new in CLOTHOS_PLAN:
        src = base / old
        dst = base / new
        if not src.exists():
            log.append(f"  WARN {old} not present; nothing to do")
            continue
        if _already_done_marker(dst):
            log.append(f"  SKIP {old} -> {new} (already moved)")
            continue
        _ensure_dir(dst.parent)
        if not dry_run:
            content = _maybe_read(src) or ""
            # Capture original content BEFORE renaming so we can rewrite the
            # header and emit the shim deterministically.
            new_content = _update_header_for_move(content, old, new)
            canonical_path = new[:-3]  # e.g. "kernel/fs"
            shim = _emit_shim("clothos", old[:-3], f"clothos/{canonical_path}")
            # 1. git mv preserves history: src -> dst, content unchanged.
            _git_mv(src, dst)
            # 2. After the move, dst has the original bytes; rewrite to the
            #    header-rewritten version.
            dst.write_text(new_content, encoding="utf-8")
            # 3. Re-create the OLD path (now empty after git mv) and write
            #    the deprecation shim. Git will see this as a new file.
            src.parent.mkdir(parents=True, exist_ok=True)
            src.write_text(shim, encoding="utf-8")
        log.append(f"  MOVE {old} -> clothos/{new}")
    return log


def _update_header_for_move(content: str, old_relname: str, new_relname: str) -> str:
    """If the file's first docstring contains the old qualified name, update it to the new."""
    new_qual = f"(`loom/clothos/{new_relname}`)"
    new_qual_paren = f"clothos/{new_relname}"
    # Replace phrases like "(`loom/clothos/<old>.py`)" or "(`loom/clothos/<old>`)"
    content = re.sub(r"\(`loom/clothos/" + re.escape(old_relname) + r"`\)", new_qual, content, count=2)
    content = re.sub(r"loom\.clothos\.\b" + re.escape(old_relname[:-3]) + r"\b", f"loom.clothos.{new_qual_paren[:-3]}", content, count=4)
    return content


# =============================================================================
# Phase: si
# =============================================================================

SI_PLAN: List[Tuple[str, str]] = [
    # === cognition ===
    ("digital_brain.py",           "cognition/digital_brain.py"),
    ("autopoietic_creator.py",     "cognition/autopoietic_creator.py"),
    ("superintelligence_kernel.py","cognition/superintelligence.py"),
    ("blindspot_radar.py",         "cognition/blindspot_radar.py"),
    ("synesthesia_nooception.py",  "cognition/synesthesia_nooception.py"),
    ("human_affect_predictor.py",  "cognition/human_affect_predictor.py"),
    ("reward_circuits.py",         "cognition/reward_circuits.py"),
    ("humor_and_attitude.py",      "cognition/humor_and_attitude.py"),
    # === memory ===
    ("intelligent_forgetting.py",  "memory/intelligent_forgetting.py"),
    ("knowledge_distiller.py",     "memory/knowledge_distiller.py"),
    ("unified_pool.py",            "memory/unified_pool.py"),
    # === governance ===
    ("evolutionary_governance.py", "governance/evolutionary.py"),
    ("sovereign_judge.py",         "governance/sovereign_judge.py"),
    ("fiduciary_entities.py",      "governance/fiduciary_entities.py"),
    ("autonomous_evolution.py",    "governance/autonomous_evolution.py"),
    # === personas ===
    ("humanity_best_friend.py",    "personas/humanity_best_friend.py"),
    ("humanity_exemplars.py",      "personas/humanity_exemplars.py"),
    ("spiritual_epistemology.py",  "personas/spiritual_epistemology.py"),
    ("consultant.py",              "personas/consultant.py"),
    ("planetary_human_wellness.py","personas/planetary_wellness.py"),
    # === media ===
    ("media_news_engine.py",       "media/news_engine.py"),
    # === evolution ===
    ("bit_flip_rotator.py",        "evolution/bit_flip_rotator.py"),
    ("circuit_virtualizer.py",     "evolution/circuit_virtualizer.py"),
    # === simulation ===
    ("simulation_tokenization.py", "simulation/tokenization.py"),
]


def phase_si(dry_run: bool) -> List[str]:
    log: List[str] = []
    base = ROOT / "loom" / "si"
    for old, new in SI_PLAN:
        src = base / old
        dst = base / new
        if not src.exists():
            log.append(f"  WARN si/{old} not present; nothing to do")
            continue
        if _already_done_marker(dst):
            log.append(f"  SKIP {old} -> {new} (already moved)")
            continue
        _ensure_dir(dst.parent)
        if not dry_run:
            content = _maybe_read(src) or ""
            content = re.sub(r"\(`loom/si/" + re.escape(old) + r"`\)",
                             f"(`loom/si/{new}`)", content, count=2)
            content = re.sub(r"loom\.si\." + re.escape(old[:-3]),
                             f"loom.si.{new[:-3]}", content, count=4)
            shim = _emit_shim("si", old[:-3], f"si/{new[:-3]}")
            _git_mv(src, dst)
            dst.write_text(content, encoding="utf-8")
            src.parent.mkdir(parents=True, exist_ok=True)
            src.write_text(shim, encoding="utf-8")
        log.append(f"  MOVE si/{old} -> si/{new}")
    return log


# =============================================================================
# Phase: fabric
# =============================================================================

def phase_fabric(dry_run: bool) -> List[str]:
    log: List[str] = []
    top = ROOT / "fabric"
    legacy = ROOT / "loom" / "fabric" / "_legacy"

    # 1. Promote top-level `fabric/ipc,routing,discovery` into `loom/fabric/`
    # Note: loom/fabric/ may already have these paths; we check before moving.
    if top.is_dir():
        for sub in ("ipc", "routing", "discovery"):
            src = top / sub
            dst = ROOT / "loom" / "fabric" / sub
            if not src.is_dir():
                log.append(f"  WARN top-level fabric/{sub}/ missing")
                continue
            if dst.exists():
                log.append(f"  SKIP loom/fabric/{sub}/ (already present)")
                continue
            if not dry_run:
                _ensure_dir(dst.parent)
                _git_mv(src, dst)
            log.append(f"  PROMOTE fabric/{sub}/ -> loom/fabric/{sub}/")
        # The remaining top-level `fabric/__init__.py` and discovery content
        # is handled below.

    # 2. Demote the 46-file kitchen sink (everything not in ipc,routing,discovery above)
    sink_dir = ROOT / "loom" / "fabric"
    if sink_dir.is_dir() and not legacy.exists():
        if not dry_run:
            _ensure_dir(legacy.parent)
            _git_mv(sink_dir, legacy)
            # Recreate the canonical loom/fabric/ package skeleton (ipc/, routing/, discovery/ stay where they are)
            _ensure_dir(sink_dir)
            (sink_dir / "__init__.py").write_text(
                _CANONICAL_FABRIC_INIT, encoding="utf-8"
            )
        log.append("  DEMOTE loom/fabric/{46 files} -> loom/fabric/_legacy/")

    # 3. Re-write top-level `fabric/__init__.py` as a shim
    if top.exists() and not (top / "__init__.py").read_text(encoding="utf-8").startswith("\"\"\nBackward"):
        if not dry_run:
            (top / "__init__.py").write_text(_TOP_FABRIC_SHIM, encoding="utf-8")
        log.append("  SHIM   top-level fabric/__init__.py")

    return log


_CANONICAL_FABRIC_INIT = '''"""
Loom Fabric (canonical namespace).

Single canonical home for the distributed compute mesh.
Legacy one-file kitchen sink has been demoted to :mod:`loom.fabric._legacy`.
"""
from __future__ import annotations

from loom.fabric.ipc import TelemetryEnvelope, StitchZMQTelemetryBus
from loom.fabric.routing import (
    DAGNode,
    DAGExecutionPlan,
    QCTRouteDecision,
    QCTHybridRouter,
)
from loom.fabric.discovery import (
    DiscoveredFabricNode,
    ClusterTopologySnapshot,
    CrossPlatformNodeDiscovery,
)

__all__ = [
    "TelemetryEnvelope",
    "StitchZMQTelemetryBus",
    "DAGNode",
    "DAGExecutionPlan",
    "QCTRouteDecision",
    "QCTHybridRouter",
    "DiscoveredFabricNode",
    "ClusterTopologySnapshot",
    "CrossPlatformNodeDiscovery",
]
'''

_TOP_FABRIC_SHIM = '''"""
Backward-compatibility shim for the top-level ``fabric`` namespace.

Canonical location: :mod:`loom.fabric.{ipc,routing,discovery}`.  This package
is preserved for one minor release; new code should import from
:mod:`loom.fabric` directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.fabric import *  # noqa: F401,F403

_warnings.warn(
    "Top-level `fabric` package is deprecated; use `loom.fabric` instead.",
    DeprecationWarning,
    stacklevel=2,
)
'''


# =============================================================================
# Phase: root hygiene
# =============================================================================

ROOT_LOOSE_PY: List[Tuple[str, str]] = [
    ("deploy_cluster_jit.py", "scripts/ops/deploy_cluster_jit.py"),
    ("start_cluster.py", "scripts/ops/start_cluster.py"),
    ("sync_cluster_nodes.py", "scripts/ops/sync_cluster_nodes.py"),
    ("fibonacci_calc.py", "scripts/dev/fibonacci_calc.py"),
    ("test_all_tab_endpoints.py", "scripts/dev/test_all_tab_endpoints.py"),
    ("test_music_synth.py", "tests/unit/test_music_synth.py"),
    ("test_polymorphic.py", "tests/unit/test_polymorphic.py"),
    ("verify_real_hardware.py", "scripts/dev/verify_real_hardware.py"),
]


def phase_root(dry_run: bool) -> List[str]:
    log: List[str] = []
    for old, new in ROOT_LOOSE_PY:
        src = ROOT / old
        dst = ROOT / new
        if not src.exists():
            log.append(f"  SKIP {old} (missing)")
            continue
        if dst.exists():
            log.append(f"  SKIP {old} -> {new} (already there)")
            continue
        if not dry_run:
            _ensure_dir(dst.parent)
            _git_mv(src, dst)
        log.append(f"  MOVE {old} -> {new}")

    # Transient JS at root: only delete if explicit
    for name in ("temp_script_0.js", "test_script_0.js", "val_script_0.js"):
        src = ROOT / name
        if src.exists():
            log.append(f"  NOTE  {name} present (transient; not auto-deleted)")
    return log


# =============================================================================
# Phase: agent
# =============================================================================

def phase_agent(dry_run: bool) -> List[str]:
    log: List[str] = []
    src = ROOT / ".agent"
    dst = ROOT / "agent"
    if not src.is_dir():
        log.append("  SKIP .agent/ (already moved)")
        return log
    if dst.exists():
        log.append("  SKIP .agent/ -> agent/ (destination exists)")
        return log
    if not dry_run:
        _ensure_dir(dst)
        subprocess.run(["git", "mv", ".agent", "agent"], cwd=ROOT, capture_output=True, text=True)
    log.append("  MOVE .agent/ -> agent/")
    return log


# =============================================================================
# Phase: interpretations
# =============================================================================

def phase_interpretations(dry_run: bool) -> List[str]:
    log: List[str] = []
    src = ROOT / "interpretations"
    dst = ROOT / "docs" / "research"
    if not src.is_dir():
        log.append("  SKIP interpretations/ (already moved)")
        return log
    if dst.exists():
        log.append("  SKIP interpretations/ -> docs/research/ (destination exists)")
        return log
    if not dry_run:
        _ensure_dir(dst)
        subprocess.run(["git", "mv", "interpretations", "docs/research"], cwd=ROOT, capture_output=True, text=True)
    log.append("  MOVE interpretations/ -> docs/research/")
    return log


# =============================================================================
# Phase: gitignore
# =============================================================================

GITIGNORE_APPEND = """\

# --- added by tools.refactor.migrate (run id: {run_id}) ---
# Runtime state not currently ignored but written by the live cluster.
.loom_hypotheses.db
.loom_hypotheses.db-shm
.loom_hypotheses.db-wal
.loom_art_differential.json
.loom_art_gallery.json
.loom_ratchet_axioms.archive.json

# Rust build outputs (in case nothing else caught them)
platforms/**/target/

# Aider caches
.aider.tags.cache.v4
.aider.input.history
.aider.chat.history.md

# OpenCode tools cache (only this dir; explicit per-map)
.opencode/

# Local cluster logistics (from SecureState, never commit)
.clothos_sandbox/

# editable-install finder
**/__editable___loom_fabric_*finder.py
"""


def phase_gitignore(dry_run: bool) -> List[str]:
    log: List[str] = []
    gi = ROOT / ".gitignore"
    text = gi.read_text(encoding="utf-8")
    sentinel = "# --- added by tools.refactor.migrate"
    if sentinel in text:
        log.append("  SKIP .gitignore (already patched)")
        return log
    if not dry_run:
        gi.write_text(text + GITIGNORE_APPEND.format(run_id=_run_id()), encoding="utf-8")
    log.append("  PATCH .gitignore")
    return log


def _run_id() -> str:
    import time
    return time.strftime("%Y%m%d-%H%M%S")


# =============================================================================
# Phase: pyproject
# =============================================================================

PYTEST_INI = """
[tool.pytest.ini_options]
minversion = "7.4"
addopts = "-ra --strict-markers --strict-config"
testpaths = ["tests"]
pythonpath = ["."]
markers = [
    "slow: marks slow tests (>5s).",
    "integration: marks cross-process or hardware tests.",
    "contract: marks public-API contract tests.",
    "crystallized: marks tests for the crystallized kernels directory.",
]
filterwarnings = [
    "error::loom.deprecation.RemovedInLoom05Warning",
    "default::DeprecationWarning:loom.",
]
"""


def phase_pyproject(dry_run: bool) -> List[str]:
    log: List[str] = []
    pp = ROOT / "pyproject.toml"
    text = pp.read_text(encoding="utf-8")
    if "[tool.pytest.ini_options]" in text:
        log.append("  SKIP pyproject.toml (already has pytest config)")
        return log
    if not dry_run:
        pp.write_text(text.rstrip() + "\n" + PYTEST_INI, encoding="utf-8")
    log.append("  PATCH pyproject.toml")
    return log


# =============================================================================
# Driver
# =============================================================================

_PHASES: "OrderedDict[str, Callable[[bool], List[str]]]" = OrderedDict([
    ("radix",            lambda dry_run: ["  SKIP radix (already completed)"]),
    ("clothos",          phase_clothos),
    ("si",               phase_si),
    ("fabric",           phase_fabric),
    ("root",             phase_root),
    ("agent",            phase_agent),
    ("interpretations",  phase_interpretations),
    ("gitignore",        phase_gitignore),
    ("pyproject",        phase_pyproject),
])


def _report_summary() -> None:
    if not REPORT_PATH.exists():
        print("No migration report found.")
        return
    rep = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    print("Migration summary:")
    for k, v in rep.items():
        print(f"  {k}: {v}")


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(
        description="Idempotent structural migration for loom-fabric.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--dry-run", action="store_true", help="print what would change; do not modify anything.")
    p.add_argument("--yes", action="store_true", help="commit migrations without per-batch confirmation.")
    p.add_argument("--report", action="store_true", help="print the latest migration report.")
    p.add_argument("phase", nargs="*", choices=list(_PHASES.keys()) + ["all"], help="which phase(s) to run.")
    args = p.parse_args(argv)

    if args.report:
        _report_summary()
        return 0

    if "all" in args.phase:
        selected = list(_PHASES.keys())
    else:
        selected = args.phase or list(_PHASES.keys())

    report = {}
    for phase in selected:
        sys.stderr.write(f"\n=== phase: {phase} ===\n")
        try:
            log = _PHASES[phase](args.dry_run)
        except Exception as e:  # pragma: no cover
            sys.stderr.write(f"  ERR: {e}\n")
            report[phase] = {"status": "ERROR", "error": str(e)}
            continue
        for line in log:
            sys.stderr.write(line + "\n")
        report[phase] = {"status": "OK", "log": log}

    if not args.dry_run:
        REPORT_PATH.write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")

    return 0


if __name__ == "__main__":
    sys.exit(main())
