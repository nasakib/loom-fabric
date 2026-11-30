"""Repair the canonical-path references in clothos/ shim files."""
from pathlib import Path

ROOT = Path(r"C:\Users\natsa\Documents\loom-fabric")
clothos = ROOT / "loom" / "clothos"

PLAN = {
    "fs.py": "kernel/fs.py",
    "process_manager.py": "kernel/process_manager.py",
    "shell.py": "kernel/shell.py",
    "hal.py": "kernel/hal.py",
    "kernel.py": "kernel/kernel.py",
    "posix_compat.py": "kernel/posix_compat.py",
    "rosetta.py": "kernel/rosetta.py",
    "storage.py": "kernel/storage.py",
    "storage_hierarchy.py": "kernel/storage_hierarchy.py",
    "windows_symbiosis.py": "kernel/windows_symbiosis.py",
    "shapeshift.py": "kernel/shapeshift.py",
    "sdk.py": "sdk/sdk.py",
    "package_manager.py": "sdk/package_manager.py",
    "prompt_developer.py": "sdk/prompt_developer.py",
    "mcp_client.py": "sdk/mcp_client.py",
    "module_scaffolder.py": "sdk/module_scaffolder.py",
    "patriotic_covenant.py": "sdk/patriotic_covenant.py",
    "agent_cli.py": "agent/cli.py",
    "agent_controller.py": "agent/controller.py",
    "agentic_brain_framework.py": "agent/brain.py",
    "deliberation_engine.py": "agent/deliberation.py",
    "session_manager.py": "agent/session.py",
    "task_delegator.py": "agent/task_delegator.py",
    "group_chat.py": "agent/group_chat.py",
    "terminal.py": "agent/terminal.py",
    "terminal_task_engine.py": "agent/terminal_engine.py",
    "input_bridge.py": "agent/input_bridge.py",
    "master_operator.py": "agent/master_operator.py",
    "success_gauge.py": "agent/success_gauge.py",
    "salience_engine.py": "agent/salience.py",
    "thought_stream.py": "agent/thought_stream.py",
    "psychological_schema.py": "agent/psychology.py",
    "clothos_agi.py": "agent/agi.py",
    "progenetic_agent.py": "agent/progenetic.py",
    "moltbook_bridge.py": "agent/moltbook_bridge.py",
    "opencode_bridge.py": "agent/opencode_bridge.py",
    "steering_controller.py": "agent/steering.py",
    "brand.py": "personas/brand.py",
    "theme.py": "personas/theme.py",
    "muse.py": "personas/muse.py",
    "jarvis.py": "personas/jarvis.py",
    "wcos.py": "personas/wcos.py",
    "wcoss.py": "personas/wcoss.py",
    "sovereign_runtime.py": "runtime/sovereign_runtime.py",
    "sovereign_compute.py": "runtime/sovereign_compute.py",
    "autonomous_runner.py": "runtime/autonomous_runner.py",
    "continuous_24x7_orchestrator.py": "runtime/continuous_orchestrator.py",
    "unified_autonomous_engine.py": "runtime/unified_autonomous.py",
    "dev_loop.py": "runtime/dev_loop.py",
    "useful_work_engine.py": "runtime/useful_work.py",
    "self_evolution.py": "runtime/self_evolution.py",
    "self_training_knowledge_engine.py": "runtime/self_training.py",
    "work_consolidator.py": "runtime/work_consolidator.py",
    "working_memory.py": "runtime/working_memory.py",
    "crystallized_engine.py": "runtime/crystallized.py",
    "datascience_monster.py": "runtime/datascience.py",
    "diagnostics_and_ops.py": "runtime/diagnostics.py",
    "research_harvester.py": "runtime/research_harvester.py",
    "user_manager.py": "runtime/user_manager.py",
    "skill_evolver.py": "runtime/skill_evolver.py",
    "release_manager.py": "runtime/release_manager.py",
    "occipital_stream.py": "runtime/occipital_stream.py",
    "memory_continuum.py": "runtime/memory_continuum.py",
    "activity_tracker.py": "runtime/activity_tracker.py",
    "cluster_worker.py": "distributed/cluster_worker.py",
    "mesh_discovery.py": "distributed/mesh_discovery.py",
    "dual_gpu_runner.py": "distributed/dual_gpu.py",
    "fabric_optimizer.py": "distributed/fabric_optimizer.py",
    "bfcl_engine.py": "distributed/bfcl_engine.py",
    "bfcl_eval.py": "distributed/bfcl_eval.py",
    "art_differential.py": "art/differential.py",
    "art_explainer.py": "art/explainer.py",
    "art_learning_feedback.py": "art/learning.py",
    "cad_kernel.py": "art/cad_kernel.py",
    "creative_art.py": "art/creative_art.py",
    "factory_visualizer.py": "art/visualizer.py",
    "multimodal_synth.py": "art/multimodal_synth.py",
    "text_answering.py": "text/answering.py",
    "doc_parser.py": "text/doc_parser.py",
    "web_search.py": "text/web_search.py",
    "universal_file_analyzer.py": "text/file_analyzer.py",
    "file_traverser.py": "text/file_traverser.py",
    "codebase_analyzer.py": "text/codebase_analyzer.py",
    "code_interpreter.py": "text/code_interpreter.py",
    "directory_context.py": "text/directory_context.py",
    "riscv_migration.py": "riscv/migration.py",
    "riscv_tooling.py": "riscv/tooling.py",
    "riscv_tpu_emulator.py": "riscv/tpu_emulator.py",
    "x86_hal_emulator.py": "riscv/x86_hal_emulator.py",
    "dual_track_boot_builder.py": "boot/dual_track.py",
    "usb_installer.py": "boot/usb_installer.py",
    "cybersecurity.py": "cybersecurity/core.py",
    "stealth_sentry.py": "cybersecurity/stealth_sentry.py",
    "computer_wisdom.py": "cybersecurity/computer_wisdom.py",
    "ui_designer.py": "art/ui_designer.py",
    "ui_progress.py": "art/ui_progress.py",
}


def repair():
    fixed = 0
    for old_name, new_rel in PLAN.items():
        old_path = clothos / old_name
        if not old_path.is_file():
            continue
        text = old_path.read_text(encoding="utf-8")
        if "Backward-compatibility shim" not in text:
            continue
        canon_full = "clothos." + new_rel[:-3].replace("/", ".")
        if f"loom.{canon_full}" in text and f"loom.clothos.{old_name[:-3]}" in text:
            continue  # already correct
        canonical_path = new_rel[:-3]
        doc_lines = [
            '"""',
            f"Backward-compatibility shim for ``loom.clothos.{old_name[:-3]}`` "
            f"(`loom/clothos/{old_name}`).",
            "",
            f"Canonical location: :mod:`loom.clothos.{canonical_path.replace('/', '.')}`. "
            "This module is preserved for one minor release. New code should import "
            "from the canonical location directly.",
            '"""',
            "from __future__ import annotations",
            "",
            "import warnings as _warnings",
            "",
            f"from loom.clothos.{canonical_path.replace('/', '.')} import *  # noqa: F401,F403",
            "",
            "_warnings.warn(",
            f"    \"loom.clothos.{old_name[:-3]} is deprecated; "
            f"use loom.clothos.{canonical_path.replace('/', '.')} instead.\",",
            "    DeprecationWarning,",
            "    stacklevel=2,",
            ")",
        ]
        new_text = "\n".join(doc_lines) + "\n"
        if new_text != text:
            old_path.write_text(new_text, encoding="utf-8")
            fixed += 1
    print(f"repaired {fixed} shims")


if __name__ == "__main__":
    repair()
