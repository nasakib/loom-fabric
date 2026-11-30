# Package Map: `loom-fabric` / ClothOS & Loom Fabric

> **Audience:** New engineers and code‑reading agents.
> **Purpose:** One‑stop map of what every top‑level package does, what it owns, what it must not import, and which entry point to use.

If you read only one file in this repo before touching code, read this one. The `loom` namespace is the **installable Python package**; everything else is documentation, runtime state, GUI, or platform shims.

---

## 1. Top‑level layout (canonical)

```
loom-fabric/
├── AGENTS.md                 # Co-reasoning specification (read first)
├── README.md                 # Public release notes
├── DEVELOPER.md              # 7-layer modular topology & constitutional laws
├── CONTRIBUTING.md           # Onboarding, day-to-day workflow, conventions
├── LICENSE
├── pyproject.toml            # Single source of truth for build + dependencies
│
├── docs/                     # Human-facing documentation (this file lives here)
│   ├── architecture/MAP.md   # ← This file
│   ├── STYLE.md              # Coding style + module shape conventions
│   ├── api/                  # OpenAPI / CLI / MCP contract docs
│   └── research/             # Long-form research notes (was /interpretations)
│
├── src/ is NOT used. Source lives at repo root.
│
├── loom/                     # The installable Python package. Sub-packages below.
│   ├── config.py             # LoomSettings (Pydantic v2, frozen=True singleton)
│   ├── types.py              # Rust-mirroring core types (was loom_types)
│   ├── pipeline.py           # Top-level async inference pipeline (one of N)
│   ├── nexus.py              # Single canonical gateway orchestrator
│   ├── cli/                  # Typer-based CLI: `fabric`, `loom`, `clothos`, ...
│   ├── clothos/              # OS kernel + agent runtime (see §3)
│   ├── fabric/               # Distributed compute mesh (see §4)
│   ├── si/                   # Sovereign Intelligence subsystems (see §5)
│   ├── stitch/               # Memory Management Unit, allocator, profiler
│   ├── torque/               # Zero-Trust security, scrubber, enclave
│   ├── tools/                # SovereignToolbox — generic cross-domain tools
│   ├── gateway/              # FastAPI HTTP gateway (:8087)
│   ├── csp/                  # Constraint Satisf. Problems & arbitrage router
│   ├── caas/                 # Compute-as-a-Service abstractions
│   ├── hardware/             # HAL, VRAM, memory tiers, driver profiles
│   ├── models/               # Model registry, recommender, weight loaders
│   ├── math/                 # Math primitives (radix, dozenal, linalg, fft)
│   ├── radix/                # Radix subsystem (was: loom/base12/, loom/base16/)
│   │   ├── hexadecimal/      # Canonical radix: byte/nibble aligned framing
│   │   └── dozenal/          # Legacy dozenal radix (still exposed, deprecated)
│   ├── base12/               # Deprecated shim — imports loom.radix.dozenal
│   ├── base16/               # Deprecated shim — imports loom.radix.hexadecimal
│   ├── neuro/                # Cellular neurobiology & pharmacome
│   ├── pharma/               # Drug-forge pipeline
│   ├── plant/                # Genetic resource competition
│   ├── nervous_system/       # 7-lobe / Kuramoto-coupled cognition
│   ├── autonomy/             # Self-evolution loops
│   ├── caas/ arch/ atgc/
│   ├── postcomputational/    # Trace, handoff, rehydration specs
│   ├── weaving/              # Stitch/Tear/Tare atomic operations
│   └── ...                   # See §6 for the full list
│
├── apps/                     # Front-end GUIs (one consolidated tree)
│   └── loom-gui/             # Web + React-Native + screensaver, all sibling
│
├── servers/                  # MCP servers (each = one .py entry-point)
│   ├── babelforge/           # babelForge MCP server
│   └── sovereign/            # Autonomous engine MCP server
│
├── platforms/                # Rust crates for native silicon
│   ├── clothos-x86/          # x86_64 multiboot HAL
│   └── clothos-riscv/        # rv64imafdcv + PMP NAPOT enclave
│
├── tests/                    # pytest — mirrors source layout by package
│   ├── conftest.py           # Shared fixtures (DB, mock cluster, gateway client)
│   ├── unit/<pkg>/           # One test file per source file
│   ├── integration/          # Cross-package & cluster tests
│   └── contract/             # HTTP API & CLI contract tests
│
├── tools/                    # One-off scripts and operators of the repo itself
│   ├── clean_runtime_state.py# Safely prune clothos_root/, vault/, .loom_*
│   └── refactor/             # Migration drivers (run once, idempotent)
│
├── agent/                    # Live control plane (was .agent/)
│   ├── STATUS.md             # Auto-generated cluster status
│   ├── DIRECTIVES.md         # Active AD backlog
│   └── *.py                  # apply_signals_to_*
│
├── scripts/                  # Out-of-package operations
│   ├── ops/                  # Cross-machine bootstrap, install, probe
│   ├── dev/                  # Helper scripts for engineers (verify_real_hardware)
│   └── entry_points/         # Canonical launcher shims (*.bat, *.cmd, *.ps1, *.sh)
│
├── config/                   # Static, checked-in configuration
│   ├── cluster.json          # Cluster node coordinates
│   ├── hardware.json         # Hardware capability profiles
│   └── README.md             # What lives in config/ vs LoomSettings
│
├── data/                     # Sample/reference data (gitignored) — see §7
└── docs/                     # (see top of tree)
```

---

## 2. Allowed import direction (layered dependency invariant)

We follow a strict unidirectional flow, *cloned from* `DEVELOPER.md §1`:

```
                  ┌ ─ ─ presentation ─ ─ ┐
                              │
                              ▼
       ┌ ─ ─ agent / SDK / apps ─ ─ ─ ─ ─ ─ ─ ┐
                              │
                              ▼
        ┌ ─ ─ clothos kernel ─ ─ ─ ─ ─ ─ ─ ─ ┐
                              │
                              ▼
   ┌ ─ ─ gateway / fabric / stitch / torque / si ┐ ─ ─ ┐
                              │                          │
                              ▼                          ▼
                  ┌ ─ ─ radix / math ─ ─ ┐    ┌ ─ ─ hardware/HAL ─ ─ ┐
                              │
                              ▼
                  ┌ ─ ─ silicon (Rust) ─ ─ ┐
```

**A higher layer may import from a lower layer; a lower layer must NEVER import from a higher layer.**

This is enforced by code review, not by tooling. When you write a new module, ask yourself "am I calling up the stack?" If yes, refactor: lift your dependency down or invert via an interface.

---

## 3. `loom/clothos/` (the OS kernel + agent runtime)

Single canonical entry point: `loom.runtime.serve()` (FastAPI factory, port 8087).

| Sub-package | What lives here | Notes |
| --- | --- | --- |
| `loom/clothos/kernel/` | `ClothOSKernel`, `ClothFS`, `process_manager`, `shell`, `hal`, `sandbox_virtualizer`, `rosetta`, `windows_symbiosis`, `storage`, `storage_hierarchy` | Closest analog to a microkernel. |
| `loom/clothos/drivers/` | `nvidia_cuda_driver`, `amd_rocm_driver`, `apple_metal_driver`, `riscv_driver`, `robotics_driver`, `driver_manager` | Driver per backend. Standard hardware contract. |
| `loom/clothos/sdk/` | `sdk.py`, `rings`, `energy_budget`, `kuramoto_sync`, `epistemic_checkpoint`, `clothos` decorator | Public-facing decorators. |
| `loom/clothos/agent/` | `agent_cli`, `agent_controller`, `agentic_brain_framework`, `session_manager`, `task_delegator`, `group_chat`, `terminal`, `terminal_task_engine`, `input_bridge`, `muse`, `master_operator` | The agent runtime — where ChatOps sessions live. |
| `loom/clothos/runtime/` | `sovereign_runtime`, `sovereign_compute`, `continuous_24x7_orchestrator`, `autonomous_runner`, `unified_autonomous_engine`, `useless_work_engine` | Long-running, scheduled execution. |
| `loom/clothos/riscv/` | `riscv_migration`, `riscv_tooling`, `riscv_tpu_emulator` | RISC‑V portability + emulation. |
| `loom/clothos/boot/` | `dual_track_boot_builder`, `x86_hal_emulator`, `usb_installer` | Boot sequences & bootable USB. |
| `loom/clothos/text/` | `doc_parser`, `text_answering`, `web_search`, `universal_file_analyzer`, `code_interpreter` | Ingestion, search, document processing. |
| `loom/clothos/art/` | `art_differential`, `art_explainer`, `art_learning_feedback`, `cad_kernel`, `creative_art`, `factory_visualizer`, `multimodal_synth` | Signal → CAD/SVG/audio rendering. |
| `loom/clothos/personas/` | `patriotic_covenant`, `wcos`, `wcoss` | Persona/policy files. Kept separate from kernel code. |

For backward compatibility, all 117 files at the *old* `loom/clothos/X.py` path are preserved as **deprecation shims** that re-export from the new sub-package. They emit `DeprecationWarning(stacklevel=2)` once and otherwise behave identically.

Top-level convenience namespaces (everything you used to `from loom.clothos import X` continues to work, but you should prefer the sub-package):

```python
# old → new
from loom.clothos.kernel.fs import ClothFS            # preferred
from loom.clothos.fs import ClothFS                    # deprecated, still works
```

---

## 4. `loom/fabric/` (the distributed compute mesh)

There used to be **two** fabric packages — `loom/fabric/` (46-file kitchen sink) and `fabric/` at the repo root (8-file clean). The clean one was promoted; the kitchen sink was demoted to a `_legacy/` sub-package that emits deprecation warnings.

| Sub-package | What lives here | Notes |
| --- | --- | --- |
| `loom/fabric/ipc/` | `zmq_bus`, `broker_daemon` (Promoted from old `fabric/ipc/`) | ZeroMQ-based telemetry bus. |
| `loom/fabric/routing/` | `router` (Promoted from old `fabric/routing/`) | DAG planner + QCT hybrid router. |
| `loom/fabric/discovery/` | `nodes` (Promoted from old `fabric/discovery/`) | Cluster membership & topology. |
| `loom/fabric/cluster/` | `cluster`, `actors`, `unified_gpu_mesh`, `cluster_discovery`, `bandwidth_mesh`, `bicameral_dyad`, `system_config`, `tile_mesh` | Ray cluster + GPU mesh. |
| `loom/fabric/dashboard/` | `dashboard_server` + HTML templates | HTTP entry on :8087. |
| `loom/fabric/state/` | `state_store` (Phase 2 SQLite WAL) + `hypothesis_store` | Durable state. |
| `loom/fabric/telemetry/` | `task_manager_telemetry`, `super_traceability`, `port_manager`, `self_healing` | Cross-machine telemetry. |
| `loom/fabric/ops/` | `startup_manager`, `node2_*`, `installer`, `check_parents`, `inspect_node2_*` | Day-2 ops. *Many* of these are duplicated across `scripts/ops/` — see CONTRIBUTING.md §3 for the audit. |
| `loom/fabric/_legacy/` | The original 46-file kitchen sink, deprecated. | Will be removed in `loom 0.5`. |

Single canonical entry points exposed:

```python
from loom.fabric import Cluster             # Ray cluster
from loom.fabric.dashboard import app      # FastAPI gateway
from loom.fabric.discovery import discover_nodes
```

---

## 5. `loom/si/` (Sovereign Intelligence)

`si/` was 30 flat files; split into 5 sub-packages by concern:

| Sub-package | What lives here | Examples |
| --- | --- | --- |
| `loom/si/cognition/` | Digital brain, autopoietic creator, superintelligence kernel | `digital_brain.py`, `autopoietic_creator.py`, `superintelligence_kernel.py` |
| `loom/si/memory/` | Intelligent forgetting, knowledge distiller | `intelligent_forgetting.py`, `knowledge_distiller.py` |
| `loom/si/governance/` | Fiduciary entities, sovereign judge, evolutionary governance, reward circuits | `evolutionary_governance.py`, `sovereign_judge.py`, `fiduciary_entities.py`, `reward_circuits.py` |
| `loom/si/personas/` | Humanity best friend, exemplars, humor, consultant | `humanity_best_friend.py`, `humor_and_attitude.py`, `consultant.py`, `spiritual_epistemology.py` |
| `loom/si/media/` | Media news engine + intelligence cache | `media_news_engine.py` + `media_intelligence_cache.json` |
| `loom/si/evolution/` | Autonomous evolution, bit-flip rotator | `autonomous_evolution.py`, `bit_flip_rotator.py` |

---

## 6. The full alphabetical inventory

`loom/`
- `arch/`, `atgc/`, `autonomy/`, `base12/`, `base16/`, `caas/`, `cli/`, `clothos/`, `csp/`, `fabric/`, `gateway/`, `genetics/`, `governance/`, `hardware/`, `math/`, `models/`, `nervous_system/`, `neuro/`, `pharma/`, `plant/`, `postcomputational/`, `radix/`, `si/`, `stitch/`, `tools/`, `torque/`, `ui/`, `virtual_device/`, `weaving/`

---

## 7. State, regions that are *not* source

These directories contain **runtime data**, not source code. They are gitignored. They live where the user put them on disk; the canonical path is documented:

| Region | Default | Purpose |
| --- | --- | --- |
| `clothos_root/` | `$XDG_DATA_HOME/clothos` (or `%LOCALAPPDATA%\ClothOS`) | Fake FHS root with embeddings, voice, skills (output dir, do NOT rely on it being in repo). |
| `vault/` | `$XDG_STATE_HOME/clothos/vault` | Crystallized memories, brand subtree, invariants. |
| `deliverables/`, `artifacts/` | `$XDG_STATE_HOME/clothos/{deliverables,artifacts}` | Generated reports and CAD/SVG output. |
| `.loom_*.{json,db}` | `$XDG_STATE_HOME/clothos/ledger` | Live ledger, hypothesis DB, ratchet axioms. |
| `sovereign_vault/`, `exports/`, `traces/` | parent of clothos_root | Mirrors above. |

Use `tools/clean_runtime_state.py` to prune safely.

---

## 8. How to get started

1. Run `pip install -e .` (or `uv sync`).
2. Run `pytest tests/unit -x` to verify the package loads.
3. Read `CONTRIBUTING.md §2` (workflow) + `docs/STYLE.md`.
4. Pick a `loom/<package>/` directory; read its `__init__.py` for an "Owns X, exposes Y" map.
5. Open a PR; `agent/STATUS.md` updates nightly from the autonomous worker.
