# ClothOS & Loom Fabric

A local-first AI workspace: a FastAPI dashboard on `:8087`, an agent CLI that
talks to locally installed Ollama models, hardware telemetry, a VRAM/layer
allocation planner, and a background experiment worker that runs real
OpenCL workloads on an AMD GPU.

Everything below describes code in this repository. Simulated components are
listed explicitly at the end; nothing here claims capabilities the code does
not have.

---

## What it actually does

1. **Dashboard and chat workspace** (`loom/fabric/dashboard_server.py`, `:8087`).
   Five views: chat/prompt routing, research notes, 3D CAD and media, safety
   checks, and system/port monitoring. Live data arrives over SSE from
   `psutil` and NVML where available.
2. **Agent CLI** (`loom/clothos/agent/cli.py`, `clothos-agent`).
   Multi-turn sessions, file and terminal tools, sandbox/full-access modes,
   model selection. Inference goes to a local Ollama server on `:11434`.
3. **Hardware telemetry and bench kernels** (`loom/stitch/profiler.py`,
   `loom/fabric/rx580_compute.py`). NVML/NVIDIA queries, OpenCL device
   enumeration, and real OpenCL kernels (e.g. Kuramoto phase sweeps) on AMD
   hardware.
4. **Layer/VRAM planner** (`loom/stitch/allocator.py`). Deterministic
   transformer memory budgeting: layers, GQA, KV cache, quantization, and a
   per-device split plan. It produces a plan; it does not itself run
   cross-vendor inference.
5. **24/7 experiment worker** (`loom/clothos/runtime/useful_work.py`).
   PID-locked singleton that runs the test suite, benchmarks devices, executes
   OpenCL sweeps, and writes results to `.loom_hypotheses.db` with Markdown
   briefings under `deliverables/` and `interpretations/`.
6. **Model assets** (`tools/fetch_model_assets.py`). Resumable downloads
   (HTTP Range) with expected sizes, plus ONNX MiniLM embeddings.
7. **Coding harness** (`loom/harness/`, `loomcode`). A small tool-calling agent:
   workspace-jailed file tools, shell with a destructive-command blocklist,
   redacted JSONL sessions, and Ollama models. See `docs/HARNESS.md`.
8. **Local generation** (`loom/gen/`, `loom gen`). Text through Ollama; images
   and looping GIFs rendered procedurally with Pillow (deterministic).
9. **Distillation datasets** (`loom/training/distill.py`, `loom distill`).
   Teacher-model completions, content-hash deduplicated, with a manifest.

## Quickstart (Windows)

```powershell
git clone https://github.com/nasakib/loom-fabric.git
cd loom-fabric
.\Install-ClothOS.bat      # venv + pip install -e .
.\start.bat               # start on http://127.0.0.1:8087/ and open a browser
.\tools\install_shortcut.ps1   # optional: create the ClothOS desktop shortcut
```

`start.bat -NoBrowser`, `-Silent`, `-Restart`, and `-NoOllama` are supported.
The wrappers in `~/.loom/bin` are on `PATH` and provide `loom`, `clothos`,
`clothos-agent`, `clothsh`, `loomcode` (LoomCode/OpenCode), and `loomagent`
(native harness).
Linux/macOS:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
loom serve --port 8087
```

## CLIs

| Command | What it does |
| --- | --- |
| `clothos` | Starts ClothOS + Loom + Ollama + OpenCode (new minimal dispatcher: `loom/clothos/minimal.py`) |
| `clothos-agent` | Interactive agent CLI (`loom/clothos/agent/cli.py`) |
| `clothsh` | POSIX-flavoured shell over the ClothOS kernel shim |
| `loom` | Fabric CLI: `status`, `probe`, `shard`, `models`, `serve`, `recommend` |
| `loom clothos` | Measured host report + layer-allocation preview |
| `loomcode` | LoomCode harness (OpenCode + Loom provider/agent) |
| `loomagent` | Native Loom harness (`loom/harness`) |
| `clothos code` | Same harness through the ClothOS dispatcher |
| `loom gen <text\|image\|video\|code>` | Local generation |
| `loom distill` | Teacher-to-student dataset generation |

## Coding harness

```powershell
loomcode -p "add a test for loom/harness/tools.py and run it"
loomcode --permission read-only -p "explain the allocator KV-cache math"
loomcode            # interactive session
```

Permissions are `read-only`, `workspace-write` (default), and
`danger-full-access`; secrets are refused in all three. Commands never use
`shell=True` and machine-wide destructive commands are blocked. Details:
`docs/HARNESS.md`.

## Generation

```powershell
loom gen text "explain zero-copy IO" --model qwen2.5:7b
loom gen image "purple loom over stars" -o generated/loom.png
loom gen video "orbiting rings" --seconds 3 --fps 12
loom gen code "create a FastAPI health endpoint" -w generated_service
```

Text is a real model call. Images and GIFs are procedural and deterministic
(same prompt, same bytes) because no diffusion backend is installed.

## Distillation

```powershell
loom distill --teacher llama3.3:70b --student loom-sovereign-fast:latest --count 32
```

Writes deduplicated JSONL plus a manifest under `data/training/`. This builds
a dataset; fine-tuning uses external tooling (llama.cpp, axolotl).

## Harnesses and integrations

- **`loomcode`** — LoomCode: the Loom network harness, built on OpenCode (MIT).
  Provider, `loom` agent, gateway auto-start, Loom models, violet/gold splash,
  and the `shadesofpurple` TUI theme are preconfigured (`integrations/opencode/BRAND.md`).
- **`loomagent`** — the native Python agent (line mode; `--tui` for Textual).
- **`loom-opencode`** — alias for `loomcode`.
- **free-code** — kept unmodified and local-only; see
  `integrations/free-code/README.md` for why it is not rebranded.

OpenCode is Copyright (c) 2025 opencode, MIT License; see
`integrations/opencode/LICENSE` and `NOTICE.md`. LoomCode is a configuration and
launcher, not a fork of OpenCode's source.

## Two-node sync

```powershell
python tools/sync_nodes.py --build --deploy --verify
```

Packs the source tree (excluding venvs, git data, runtime state, databases, logs,
and media), writes `loom/fabric/sync_bundle.zip`, and has Node 2 pull it from
Node 1's dashboard, extract it into the same repo path, and verify the imports.
Node 2 must expose its dashboard on `:8087`. The deploy path uses the host shell
fallback, which requires both a cluster-node source IP and the shared fabric
token (`X-Fabric-Token`); without a valid token the endpoint returns 401.

## Hardware support

| Vendor | Path | Status |
| --- | --- | --- |
| NVIDIA | NVML / `nvidia-smi` telemetry; Ollama CUDA | Probed and reported |
| AMD | OpenCL device + kernels (RX 580 tested) | Probed; kernels run |
| CPU / Apple | host telemetry only | Probed |
| RISC-V | none | Not supported. `loom probe --riscv` reports `detected: false` unless the host is actually RISC-V |

There is **no** cross-vendor transformer sharding: a model cannot currently be
split across an NVIDIA and an AMD GPU by this code.

## Tests

```powershell
python tools/smoke_test.py
python -m pytest tests -q
```

Prune redundant runtime state (dry run by default):

```powershell
python tools/prune_state.py                 # report
python tools/prune_state.py --apply --files # backup + delete + vacuum
```

CI (`.github/workflows/core-tests.yml`) runs a hermetic subset on
`windows-latest`. The full suite requires GPUs, Ollama, and Windows shell
integration, so it is not fully hermetic; several suites time out when those
are unavailable.

## Simulated components (not measurements)

These modules are software toys or UX metaphors. They are labelled `SIMULATED`
in their docstrings and must not be cited as results:

- `loom/clothos/biomolecular_engine.py` — codon/CRISPR/immune "biosphere"
  simulation mapped onto plain data structures.
- `loom/si/neurochemistry.py` and the `/api/neuro/*` dashboard endpoints —
  pharmacokinetic-style ODEs driving UI mood indicators, not physiology.
- `loom/si/superintelligence_kernel.py` — multi-branch prompt sampling plus a
  lexical keyword score; not a truth metric.
- `loom/clothos/polymorphic_radix.py` — base conversion and fraction-
  termination metrics; no effect on model quality or hardware.

## Repository layout

```
loom/harness/     coding agent: tools, provider, sessions, CLI
loom/gen/         procedural image/video and text generation
loom/training/    distillation dataset generation
loom/clothos/     ClothOS runtime, agent CLI, kernel shims, art/CAD
loom/fabric/      dashboard server, telemetry, worker, state store
loom/stitch/      profiler (NVML/OpenCL) and allocator
loom/torque/      request routing, scrubbing, scheduling
loom/si/          demo cognitive/UX layer (partly simulated)
loom/gateway/     FastAPI gateway and Ollama bridge
tests/            pytest suite
tools/            smoke test, asset fetcher, refactor and cleanup helpers
```

## Credits

- **OpenCode** (MIT) — LoomCode harness foundation; see `integrations/opencode/LICENSE`.
- **ShawSumma** — JIT work behind the Universal JIT used by ClothOS/Loom
  (`ShawSumma/jitlib`, `FastVM/minivm`).

See `CREDITS.md` for details.

## License

AGPL-3.0-or-later. See `LICENSE`.
