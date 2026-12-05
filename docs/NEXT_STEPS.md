# NEXT_STEPS - `loom-fabric`

> Running document. Update it when you finish something, not when you remember.
> **Last updated:** 2026-12-05
> **New to the project?** Start with `docs/MASTER_CONTEXT_HANDOFF.md` - it is the canonical
> onboarding document and links back here for the live task list.

---

## Status

- **Release:** v0.3.0 on `master` (PR #2, `98d441fe`), plus the post-release consolidation below.
- **Health:** hermetic suite `571 passed, 36 deselected`; CI green on `9e8620b3`;
  `ruff --select E9,F821,F811,F823` clean.
- **Runtime:** dashboard on `:8087` restarted with the current tree; 24/7 worker supervised by
  `Start-24-7-Compute.bat` (canonical module path).

## Done recently

- Added `docs/MASTER_CONTEXT_HANDOFF.md`: single onboarding/context document (architecture,
  runtime topology, feature status, boundaries, security, testing, providers, open work).
- Added `loom/harness` (`loomcode`): workspace-jailed tools, Ollama tool loop, redacted sessions,
  permission modes; `clothos code` dispatches to it.
- Added `loom/gen` (`loom gen text|image|video|code`) with deterministic procedural PNG/GIF output.
- Added `loom/training/distill.py` (`loom distill`): deduplicated teacher->student JSONL + manifest.
- Added `tools/prune_state.py` (dry-run default) and pruned runtime state: 20,591 superseded
  deliverables removed (500 kept), DB 455 MB -> 124 MB, WAL 693 MB -> 125 MB. Backup in
  `.loom_backups/`.
- Deliverable synthesis now fingerprints the findings set and skips identical reports.
- Removed fake RISC-V/x86 "kernel" crates and the virtual-CUDA torch shim; hardware claims now
  come from probes only.
- Fixed the 24/7 worker silently exiting: launcher pointed at a deprecated shim without a
  `__main__` block; now uses `loom.clothos.runtime.continuous_orchestrator`.
- Fixed orchestrator workspace root (`parents[3]`) so deliverables stay in the repo, not `loom/`;
  same fix in `crystallized.py` and `memory_continuum.py`. Removed the duplicate `loom/deliverables/`
  tree (its unique report was copied to `deliverables/` first).
- Added desktop shortcut `ClothOS.lnk` via `tools/install_shortcut.ps1`.
- Added `docs/CONVENTIONS.md`, `docs/HARNESS.md`, ruff config, and a `hardware` pytest marker.
- Added `tools/sync_nodes.py`; synced 753 source files to Node 2, installed Pillow and
  `loom-fabric==0.3.0` there, and restarted both dashboards. Verified identical
  `dashboard_server.py` hashes on both nodes.
- Installed the `loomcode` wrapper in `~/.loom/bin` and refreshed the `clothos`/
  `clothsh` wrappers on both nodes; `~/.loom/bin` is on the user PATH on each.
- Restricted `/api/os/shell/exec` to cluster-node/loopback clients and now requires
  the shared `X-Fabric-Token` (constant-time compare, fail-closed). Same guard on
  host VFS writes under `/mnt/`; `tools/sync_nodes.py` sends the token.

## Next

1. ~~Authenticate the remaining mutating dashboard routes (`/api/agent/directive`,
   `/api/cluster/action`, `/api/files/analyze`)~~ (Done 2026-12-05).
- Added SI context: durable per-workspace tab/task/chat state (`/api/si/context`),
  dashboard restore, escaped chat rendering, and conversation context on inference.
- Added `loom dataset` (versioned store), `loom train` (Axolotl/llama.cpp/
  Modelfile export), and the QLoRA continual-training run (`weft-4b-v2`).
- Added LoRA/six-tool `weft` tools to the harness (`loom_gen_image`,
  `loom_gen_video`, `loom_jit`, `loom_models`, `loom_status`).
- Added Fourier CAD instruments (`docs/FOURIER_VISUALS.md`): named measured-spectrum
  captures, spectral drift against a fresh measurement, dashboard controls, and a
  headless `weft fourier status|save|list|drift|export|delete` CLI.
- Added an opt-in HuggingFace diffusion backend (`docs/DIFFUSION.md`): `loom/gen/diffusion.py`
  loads a Stable Diffusion pipeline from the hub cache, honours an explicit offline mode,
  and reports provenance so procedural plates are never presented as model output.
  `loom gen backend`, `loom gen fetch`, and `loom gen image --backend` expose it; the media
  studio and `loom_gen_image` tool carry the backend in their records. Verified with a real
  512px, 8-step `segmind/tiny-sd` render on CPU (39.8 s).
- Added `loomcode --tui` (Textual) and `integrations/opencode` (Loom provider via
  the gateway on :8002) plus `integrations/free-code` local-only notes.
- Authenticated the remaining mutating dashboard routes (`/api/agent/directive`,
  `/api/cluster/action`, `/api/files/analyze`) with `require_loopback_or_token`
  (`loom/security.py`), keeping loopback unaffected unless `LOOM_TRUST_LOOPBACK=0`;
  verified in `tests/test_security.py` and documented in `SECURITY.md` / `docs/ENVIRONMENT.md`.

## Next
2. Delete or quarantine the simulation layer (`loom/si`, `loom/neuro`) and its dashboard panels.
2. Split `loom/fabric/dashboard_server.py` into routers; move harness/gen endpoints into it.
3. Make the full suite hermetic and green; remove 45 s timeout flakes.
4. Add ffmpeg video export (the diffusion backend and its provenance rules landed in `docs/DIFFUSION.md`).
5. Replace distillation with an actual fine-tuning run on a GPU runner.