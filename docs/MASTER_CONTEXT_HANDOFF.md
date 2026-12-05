# MASTER CONTEXT HANDOFF - loom-fabric

> Single entry point for a new agent picking up this repository.
> Read this first, then the documents it points at.
> **Written:** 2026-12-03 (local) - **HEAD at writing:** `a4c57e4a` - **Branch:** `master`

---

## 1. What this system is

**Loom Fabric** is a local-first AI workspace that runs entirely on the user hardware.
It is not a cloud client: model inference, telemetry, artifact synthesis and the 24/7
compute worker all run against a local GPU node and an optional second node on the LAN.

Three names, one stack:

| Name | Meaning |
| --- | --- |
| **ClothOS** | The operating-system layer: kernel/HAL abstractions, dual-track RISC-V + x86 emulators, POSIX subsystem, diagnostics, the visual command center. |
| **Loom Fabric** | The distributed compute layer: gateway, QCT hybrid router, ZeroMQ telemetry mesh, dual-GPU VRAM pool, node discovery, the 24/7 orchestrator. |
| **Weft** (`weft`) | The coding agent harness: workspace-jailed tools, Ollama/gateway tool loop, redacted sessions, permission modes, TUI. |

**Owner:** Najmos Sakib / VectorCore Holdings, LLC. **Licence:** AGPL-3.0-or-later with a
commercial exception (see `LICENSE`). Product strings and credits live in `loom/brand.py`.

---

## 2. Snapshot at handoff

| Fact | Value |
| --- | --- |
| Repo root | `C:/Users/natsa/Documents/loom-fabric` |
| Branch / HEAD | `master` @ `9e8620b3`, level with `origin/master` |
| Release | `pyproject.toml` says `1.0.0rc1`; tags `v0.3.0`, `v1.0.0rc1`, `v1.0.0-clothos-sovereign` |
| Python | 3.14.4 in `.venv` (requires >=3.10; CI covers 3.10 and 3.12) |
| Hermetic suite | **`576 passed, 42 deselected`** in ~93 s (network-guarded) |
| Lint | `ruff check loom tests --select E9,F821,F811,F823` - clean |
| CI | green on `9e8620b3` (Linux/Windows/macOS x 3.10/3.12, lint, clean wheel) |
| Dashboard | `http://127.0.0.1:8087` - **UP** |
| Gateway | `http://127.0.0.1:8002` - **UP**, `/health` reports healthy |
| Ollama | `http://127.0.0.1:11434` - **UP** |

**Uncommitted, deliberately left alone** (pre-existing/runtime, not the last feature):
`deliverables/archives/ClothOS_Master_Architecture_Compendium.explainer.md`,
`tools/clean_runtime_state.py`, untracked `data/`, `deliverables/LATEST_24X7_*`,
`scripts/deploy_rpc_to_head.py`. Do not `git add -A` blindly.

---

## 3. Repository map

```text
loom/
  cli/              fabric + loom entry points (Typer); sub-apps: gen, dataset, si, worker,
                    tool, plant, shapeshift, drug
  harness/          weft coding agent: cli.py, agent.py, tools.py, provider.py, endpoint.py,
                    session.py, tui.py, environment.py, loom_tools.py, fourier_cmd.py
  fabric/           dashboard_server.py (FastAPI + inline HTML UIs), cluster_discovery.py,
                    continuous_worker.py, node2_*.py, port_manager.py, state_store.py,
                    system_config.py, master_dashboard.html, visual_dashboard.html
  gateway/          app.py - OpenAI-compatible (/v1/chat/completions, /v1/models) and
                    Anthropic-compatible (/v1/messages) gateway on :8002
  clothos/
    kernel/         HAL, process manager, filesystem
    runtime/        continuous_orchestrator, unified_autonomous, self_training, diagnostics,
                    activity_tracker, crystallized, memory_continuum
    art/            creative_art, cad_kernel (parametric STEM meshes -> STL/STEP),
                    differential, ui_progress
    distributed/    cluster_worker (head/worker roles)
    text/           code_interpreter, file_traverser, generation
    cybersecurity/  security tooling / red-team scope tests
  si/               narrative cognition layer: deliberation, neurochemistry, sovereign judge,
                    personas, spiritual epistemology (see section 7)
  visualization/    fourier.py - measured-signal DFT, spectral solids, instruments
  stitch/           hardware profiler, cross-platform node profiling
  training/         distill.py, corpora, QLoRA/Modelfile export helpers
  tools/            caliper (redaction/security), pruning helpers
  security.py, metrics.py, brand.py, paths.py, platform_compat.py, plant.py, ...
apps/               loom-react-native (Expo source), loom-desktop launcher
guis/               static GUI bundles: web-app, desktop-hud, neuro-screensaver, shared,
                    serve_guis.py, index.html (react-native-app is a BUILD OUTPUT, see 12)
scripts/windows/    canonical launchers (Start-ClothOS-System.ps1, Install-ClothOS.bat, ...)
tests/              84 files; markers: slow, integration, contract, crystallized, hardware
docs/               the documents in section 16
args/ artifacts/ deliverables/ evals/ reports/ data/ .loom/   runtime state & outputs
```

**Runtime state** lives outside git under `~/.loom/` (`harness.json`, `backend.json`,
`openrouter.key`, `logs/`, sessions) and under `data/` + `deliverables/` in the repo.
`state_store.py` (SQLite WAL) atomically replaces the legacy JSON files (`cluster.json`,
`fiber_leases.json`, `sl_gas_ledger.json`, `.clothos_learned_patterns.json`).

---

## 4. Runtime topology

```text
browser --> dashboard :8087  (FastAPI, token-guarded mutations, SSE telemetry)
                 |
                 +--> gateway :8002  (OpenAI/Anthropic-compatible; routes to Ollama or cloud)
                 |         +--> Ollama :11434  (qwen2.5:7b, qwen2.5-coder, loom-* aliases)
                 +--> ZeroMQ telemetry mesh (:5557/:5559) + Ray head on Node 2
                 +--> 24/7 worker (scripts/windows/Start-24-7-Compute.bat)
```

Two nodes are intended: `skyTech-Worker` (Node 1, RTX 3060 + RX 580, dashboard) and
`Ryzen7-Head` (Node 2, head/decider). Discovery is measured (`loom/harness/environment.py`,
`loom/stitch/profiler.py`); do not reintroduce hardcoded peer IPs or fabricated VRAM claims.

Canonical startup:

```powershell
.\\start.bat -NoBrowser -Silent      # thin wrapper -> scripts/windows/Start-ClothOS-System.ps1
```

The `.ps1` resolves the repo root by walking up to `pyproject.toml`, starts Ollama if needed,
starts the dashboard, probes `/api/health` for up to 60 s, and is idempotent.

---

## 5. Entry points

| Command | Module | Purpose |
| --- | --- | --- |
| `loom` / `fabric` | `loom.cli.main:app` | platform CLI; sub-apps plus serve/doctor |
| `weft` (alias `loomagent`) | `loom.harness.cli:main` | coding agent: run, set-key, add-provider, models, endpoint, env, context, providers, fourier |
| `python -m loom.fabric.dashboard_server` | FastAPI app | dashboard on `:8087` (`/`, `/visuals`, `/guis`, `/metrics`) |
| `python -m loom.gateway.app` | FastAPI app | gateway on `:8002` |

Useful commands:

```powershell
weft run -m loom/loom-sovereign-fast:latest 'Reply with exactly OK'
weft env                                   # measured GPU/RAM/git/Ollama/gateway/peers
weft context [--json|--clear]              # per-workspace tab/task/chat state
weft fourier status|save|list|drift|export|delete   # measured-spectrum CAD CLI
python -m pytest tests -q -m "not hardware and not integration"
```

---

## 6. Feature status

### Working and verified

- Dashboard (`:8087`) with live telemetry (CPU/GPU/RAM, SSE at 10 Hz), rich dark UI, escaped
  chat rendering, SI context restore, Fourier Spectral 3D card + instruments, CAD workbench.
- Gateway (`:8002`): `/v1/chat/completions` (streaming + non-streaming, tool calls preserved),
  `/v1/models`, `/v1/messages` Anthropic drop-in, `/health`, `/metrics` (OpenMetrics).
- Weft harness: workspace-jailed tools, permission modes (`read-only` / `workspace-write` /
  `danger-full-access`), redacted sessions, Ollama + gateway providers, Textual TUI.
- Parametric STEM CAD kernel: 5 engineering archetypes + measured Fourier solid; binary STL,
  ASCII STL and ISO-10303-21 AP214 STEP exports; vertex/volume/area/bounds invariants.
- Opt-in HuggingFace diffusion backend (`docs/DIFFUSION.md`): lazy `StableDiffusionPipeline`,
  gate (`off`/`on`/`auto`), offline mode, model-id validation, pipeline cache, fetch helper,
  and provenance on every image. `loom gen image --backend`, `gen backend`, `gen fetch`, the
  media studio, and the `loom_gen_image` tool all report which backend ran.
- Measured Fourier pipeline: DFT amplitude/phase/energy, waveform, spectral solids, named
  instrument captures, spectral drift (`docs/FOURIER_VISUALS.md`).
- 24/7 worker + orchestrator, state store, diagnostics, pruning, node sync.

### Opt-in by environment

| Feature | Gate |
| --- | --- |
| Python code execution (interpreter/sandbox eval) | `LOOM_ENABLE_CODE_EXEC=1` - in-process, **not a sandbox** |
| Native toast notifications | `LOOM_ENABLE_TOASTS=1` (dashboard setting) |
| Remote access to dashboard/gateway mutations | `X-Fabric-Token` = contents of `.loom_master_token` |

### Intentionally removed (do not resurrect)

- Fake RISC-V/x86 kernel crates under `platforms/` and the virtual-CUDA torch shim.
  Hardware claims come from probes; `platforms/` is not part of the product.
- Destructive Node 2 launcher behaviour (killing all Python, deleting state DBs).
- Unauthenticated GitHub MCP entry in OpenCode config (401 noise).
- All executable `shell=True` call sites in `loom/`.

---

## 7. Honest boundaries

Read this before repeating claims:

1. **`loom/si` and `loom/neuro` are a narrative/demo cognition layer**, not a validated
   cognitive architecture. Several dashboard panels present them as real. Deleting or clearly
   labelling them is an open task (section 12). Do not build user-facing claims on them.
2. **Images are procedural by default.** A real diffusion backend exists but is opt-in
   (`LOOM_DIFFUSION`), and every render states its provenance; with the gate off the output is
   deterministic Pillow synthesis. Video is still procedural GIFs; ffmpeg export is not wired.
3. **Distillation** produces deduplicated teacher->student JSONL; it is not a trained model run.
   The QLoRA run is a separate, GPU-dependent workflow.
4. **The Fourier visualisation analyses measured process telemetry only** (CPU, NumPy burst,
   request latency). No telemetry means `ready: false`; the code never invents a signal.
5. **Frequencies are cycles per sample/poll interval**, not hertz.

---

## 8. Security model

- `loom/security.py` provides `TokenGuardMiddleware`, CORS bounds, redaction
  (`loom/tools/caliper.py`) and the `require_code_execution()` gate.
- Loopback (`127.0.0.1`/`::1`) is trusted. Non-loopback clients must send
  `X-Fabric-Token: <master token>`; comparison is constant-time and **fail-closed**.
- `.loom_master_token` is the shared secret (also used by `tools/sync_nodes.py`).
- `/api/os/shell/exec` is guarded; the remaining mutating dashboard routes
  (`/api/agent/directive`, `/api/cluster/action`, `/api/files/analyze`) now
  also enforce `require_loopback_or_token` (loopback unaffected unless
  `LOOM_TRUST_LOOPBACK=0`; non-loopback without a valid token fails closed with 401).
- The in-process code interpreter is full-trust. The env var is a guard-rail, not a sandbox.

---

## 9. Testing and CI

```powershell
# hermetic core (what CI runs)
python -m pytest tests -q -m "not hardware and not integration" --timeout=20
# everything incl. integration (needs Ollama/GPU/network; may be slow or fail off-workstation)
python -m pytest tests -q -p no:cacheprovider
# lint used by CI
python -m ruff check loom tests tools --select E9,F821,F811,F823
python tools/smoke_test.py
```

Markers (registered in `pyproject.toml`):

| Marker | Why it is excluded from the hermetic run |
| --- | --- |
| `hardware` | needs a GPU/OpenCL device/Ollama or a specific dual-GPU topology |
| `integration` | real model inference, external network, built GUI bundles, 24/7 pipeline, OS services |

`tests/conftest.py` also installs an autouse **hermetic network guard**: any non-integration
test that tries to connect to a non-loopback host fails immediately instead of hanging on an
unreachable endpoint. If a test legitimately needs the network (or a live model), mark it
`integration`; do not raise the timeout.
| `slow` | >5 s (kept in the run unless excluded explicitly) |

Rule of thumb from the last pass: a test that performs real inference, spawns a child process
touching the OS, or asserts on built artifacts must be `integration`; one that only needs the
repo and CPU stays hermetic. Two pre-existing failures were fixed rather than hidden - the
clipboard hang (`ui_progress.ClipboardManager` now writes via Win32 ctypes) and stale layout
assertions (`platforms/`, root launchers).

---

## 10. Environment, providers, credentials

| Item | Location / value |
| --- | --- |
| Harness config | `~/.loom/harness.json` - providers: `ryzen` (Ollama LAN), `ollama` (local), `gemini` (Google OpenAI-compatible), `openrouter` |
| Active gateway backend | `~/.loom/backend.json` - currently OpenRouter `google/gemini-3.5-flash`; that key is **at its spend cap**, so cloud calls fail fast |
| Local models | `ollama list` - `qwen2.5:7b`, `qwen2.5-coder:7b/14b`, `qwen3:14b`, `gpt-oss:20b`, `loom-sovereign*` aliases |
| Optional keys | `GEMINI_API_KEY` is set at user scope and resolves; generation may return 503 under load |
| Diffusion | `LOOM_DIFFUSION` (off/on/auto), `LOOM_DIFFUSION_MODEL` (default `segmind/tiny-sd`), `LOOM_DIFFUSION_DEVICE`, `LOOM_DIFFUSION_STEPS` (default 8), `LOOM_DIFFUSION_OFFLINE`; weights in the HF hub cache (~1.06 GB) |
| Secrets | keep in env vars or `~/.loom/*.key`; never print them; use `weft set-key` (hidden input) |

Windows notes that have caused real failures:

- PowerShell **5.1** wraps native stderr as `NativeCommandError`; a successful `opencode`/`weft`
  run can still print red text. Exit codes are what matter; prefer `--format json` for scripts.
- `start.bat` is the supported double-click/script entry point; the `.ps1` lives in
  `scripts/windows/` and resolves the repo root itself.

---

## 11. Recent history (most recent first)

| Commit | Summary |
| --- | --- |
| *(pending)* | Security P0: `require_loopback_or_token` enforced on `/api/agent/directive`, `/api/cluster/action`, and `/api/files/analyze` (`tests/test_security.py`, `SECURITY.md`, `docs/ENVIRONMENT.md`) |
| `a4c57e4a` | HuggingFace diffusion backend: opt-in gate, provenance, CLI, media/tool wiring |
| `9e8620b3` | Fourier CAD instruments: named captures, spectral drift, dashboard controls, `weft fourier` CLI |
| `043b2836` | Docs: Fourier screenshots + next-step note |
| `9cae19a5` | Full suite unblocked (clipboard native, launcher root resolution, diagnostics), markers |
| `67b783b2` | Live 3D Fourier geometry from measured computation (gateway route, CAD archetype, viewer) |
| `3f358fe9` | Isolate high-resolution media generation (integration) |
| `46013bca` | OS notifications opt-in; LLM loop marked integration |
| `99587da6` | Bound recursive scans by time; skip symlinks |
| `3debefad` | CI: isolate desktop path tests; mark rc releases |
| `e594fb5e` | Real terminal execution marked integration |
| `68aa43db` | Optional JIT imports; hermetic API tests |

Earlier: loomcode/weft wrapper repair, SI context, `loom dataset`/`train`/`distill`,
gateway metrics, VFS/shell token guards, Node 2 sync.

---

## 12. Open work (prioritised)

### P0 - security

- *(Done)* Authenticated the remaining mutating dashboard routes
  (`/api/agent/directive`, `/api/cluster/action`, `/api/files/analyze`) with
  `require_loopback_or_token` and added regression tests in `tests/test_security.py`.

### P1 - remove fiction

2. **Delete or quarantine the simulation layer** (`loom/si`, `loom/neuro`) and its dashboard
   panels. *Acceptance:* imports/tests no longer depend on it; UI no longer presents simulated
   cognition as measured; the Fourier/telemetry panels still work.

### P2 - structure

3. **Split `loom/fabric/dashboard_server.py`** (~12.8k lines, ~250 routes) into routers and move
   the harness/gen endpoints into it. *Acceptance:* app imports unchanged for callers; a route
   parity test proves every old path still responds; CI stays green.

### P2 - evaluation

4. **Point the eval harness at real labelled traffic** (`loom.training.sources` / CIC-IDS2017 or
   UNSW-NB15) and beat the weak rule baseline in `loom/eval/ids.py` before training anything.
   *Acceptance:* precision/recall/F1 + confusion matrix on a held-out split, versioned suite.

### P3 - media

5. **ffmpeg video export.** The diffusion backend and its provenance rules landed
   (`docs/DIFFUSION.md`); video is still a procedural GIF. *Acceptance:* `.mp4` export
   verified end to end, with the codec/ffmpeg dependency reported honestly when missing.

### P3 - training

6. **Replace distillation-only workflow with an actual fine-tuning run** on a GPU runner.
   *Acceptance:* Axolotl/llama.cpp run with a reproducible config, loss curves, evaluated
   checkpoint.

### Nice-to-have

- `guis/react-native-app` is a build output; either wire `expo export` into the launcher/CI or
  keep its tests `integration` (current state) and document the build step.
- Clipboard/notification parity on macOS/Linux (both already no-op safely).

---

## 13. Failure playbook

| Symptom | Likely cause / fix |
| --- | --- |
| Dashboard returns 404 on a known route | stale server process - restart with `.\\start.bat -Restart -Silent` |
| `weft`/`loomcode` prints red `NativeCommandError` but exits 0 | PowerShell 5.1 stderr wrapping; harmless, use JSON output |
| `ECONNREFUSED :8002` | gateway not running; `loom`/`weft` auto-start it, or `scripts/windows/Launch-Loom-Gateway.bat` |
| Cloud model errors / spend-cap messages | OpenRouter key capped; use local Ollama providers |
| Test hangs >30 s | a test is doing real inference or spawning OS work; mark `integration` rather than raising timeouts |
| `platforms/ ... missing` assertion | stale test; that scaffolding was intentionally deleted |
| Port 8087 owned by an unexpected process | never kill blind - verify `CommandLine` matches `loom.fabric.dashboard_server` |

---

## 14. Verification recipe (after any change)

```powershell
python -m py_compile <changed files>
python -m ruff check loom tests tools --select E9,F821,F811,F823
python -m pytest tests -q -m "not hardware and not integration" --timeout=20
python tools/smoke_test.py
.\\start.bat -Restart -NoBrowser -Silent
# then probe: http://127.0.0.1:8087/api/health and /api/visual/fourier
```

For UI changes, drive the real page with the collaborative browser preview
(`preview_status` -> `preview_open` -> `preview_navigate` -> `preview_snapshot`), not a
screenshot of the source.

---

## 15. Glossary

| Term | Meaning |
| --- | --- |
| SI | Sovereign Intelligence - the demo cognition layer (`loom/si`), not real telemetry |
| QCT | Qubit-Collapse Tree / hybrid router that picks a local or cloud model tier |
| Torque | Zero-trust outbound prompt scrubber + enclave |
| Stitch | Native inference worker / telemetry bus |
| Ratchet | Monotonic-learning primitive (state may only advance) |
| BabelForge | Algorithm/MCP namespace for distributed workloads |
| sL | Spotlight-Local - neobanking/settlement partner namespace |
| Weft | The coding-agent harness (`weft` CLI) |

---

## 16. Document index

| Doc | Read when |
| --- | --- |
| `docs/NEXT_STEPS.md` | current task list and history |
| `docs/ARCHITECTURE.md` | system design |
| `docs/ENVIRONMENT.md` | machine probes and local setup |
| `docs/HARNESS.md` | weft/loomcode behaviour |
| `docs/FOURIER_VISUALS.md` | measured-signal visualisation + instruments |
| `docs/DIFFUSION.md` | optional HuggingFace diffusion backend, provenance, models, limits |
| `docs/CONVENTIONS.md` | style, structure, commit rules |
| `docs/EVAL.md`, `docs/DATASETS.md`, `docs/DATA_LICENSES.md` | evaluation and corpora |
| `SECURITY.md` (repo root) | token guard, code-exec gate |
| `docs/SI_CONTEXT.md` | per-workspace durable context |
| `docs/TRAINING.md`, `docs/ROADMAP_CLOTHOS.md` | training workflow and roadmap |
| `docs/DEVELOPER.md`, `docs/UX.md`, `docs/PORTABILITY.md` | contribution and UX |
| `docs/ClothOS_*.md`, `docs/THE_CLOTHOS_*.md` | deep architecture/planning background |

---

*If you change runtime state, add the fact to section 2; if you finish an open item, move it out
of section 12 and record the commit in section 11. Keep this document true - it is the first
thing the next agent reads.*
