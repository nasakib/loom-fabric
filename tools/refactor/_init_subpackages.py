"""Generate clothos sub-package __init__.py files that re-export everything."""
from pathlib import Path

ROOT = Path(r"C:\Users\natsa\Documents\loom-fabric")

SUBPKG_FILES = {
    "kernel": [
        "kernel.kernel", "kernel.fs", "kernel.process_manager", "kernel.shell",
        "kernel.hal", "kernel.posix_compat", "kernel.rosetta", "kernel.storage",
        "kernel.storage_hierarchy", "kernel.windows_symbiosis", "kernel.shapeshift",
    ],
    "sdk": [
        "sdk.sdk", "sdk.package_manager", "sdk.prompt_developer", "sdk.mcp_client",
        "sdk.module_scaffolder", "sdk.patriotic_covenant",
    ],
    "agent": [
        "agent.cli", "agent.controller", "agent.brain", "agent.deliberation",
        "agent.session", "agent.task_delegator", "agent.group_chat",
        "agent.terminal", "agent.terminal_engine", "agent.input_bridge",
        "agent.master_operator", "agent.success_gauge", "agent.salience",
        "agent.thought_stream", "agent.psychology", "agent.agi",
        "agent.progenetic", "agent.moltbook_bridge", "agent.opencode_bridge",
        "agent.steering",
    ],
    "personas": [
        "personas.brand", "personas.theme", "personas.muse", "personas.jarvis",
        "personas.wcos", "personas.wcoss",
    ],
    "runtime": [
        "runtime.sovereign_runtime", "runtime.sovereign_compute",
        "runtime.autonomous_runner", "runtime.continuous_orchestrator",
        "runtime.unified_autonomous", "runtime.dev_loop", "runtime.useful_work",
        "runtime.self_evolution", "runtime.self_training",
        "runtime.work_consolidator", "runtime.working_memory",
        "runtime.crystallized", "runtime.datascience", "runtime.diagnostics",
        "runtime.research_harvester", "runtime.user_manager",
        "runtime.skill_evolver", "runtime.release_manager",
        "runtime.occipital_stream", "runtime.memory_continuum",
        "runtime.activity_tracker",
    ],
    "distributed": [
        "distributed.cluster_worker", "distributed.mesh_discovery",
        "distributed.dual_gpu", "distributed.fabric_optimizer",
        "distributed.bfcl_engine", "distributed.bfcl_eval",
    ],
    "art": [
        "art.differential", "art.explainer", "art.learning", "art.cad_kernel",
        "art.creative_art", "art.visualizer", "art.multimodal_synth",
        "art.ui_designer", "art.ui_progress",
    ],
    "text": [
        "text.answering", "text.doc_parser", "text.web_search",
        "text.file_analyzer", "text.file_traverser", "text.codebase_analyzer",
        "text.code_interpreter", "text.directory_context",
    ],
    "riscv": [
        "riscv.migration", "riscv.tooling", "riscv.tpu_emulator",
        "riscv.x86_hal_emulator",
    ],
    "boot": [
        "boot.dual_track", "boot.usb_installer",
    ],
    "cybersecurity": [
        "cybersecurity.core", "cybersecurity.stealth_sentry",
        "cybersecurity.computer_wisdom",
    ],
}


def main() -> None:
    clothos = ROOT / "loom" / "clothos"
    for sub, files in SUBPKG_FILES.items():
        path = clothos / sub / "__init__.py"
        body = [
            f'"""',
            f'Sub-package: ``loom.clothos.{sub}``.',
            f'',
            f'See :mod:`loom.clothos` for the public re-exports. Each individual',
            f'module under this sub-package can also be imported directly.',
            f'"""',
            f'from __future__ import annotations',
            f'',
        ]
        for f in files:
            body.append(f'from loom.clothos.{f} import *  # noqa: F401,F403')
        path.write_text("\n".join(body) + "\n", encoding="utf-8")
        print(f"wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
