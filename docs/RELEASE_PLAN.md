# Loom Fabric: release audit and plan of action

Audited 2026-12-02 at `62c4551d` (master, 13 commits ahead of origin, dirty tree).
Goal: one installable, machine-independent, industry-grade product.
This file is the handoff: an executor model works through it phase by phase.

## 1. Verdict

The code runs and is honestly documented, but it is a workstation, not a product.
It only works as an editable install inside this repo on this machine. Four blockers:

1. **Not installable.** The built wheel contains 0 HTML/JSON files, so the dashboard UI is missing outside an editable install. It also ships 68 git-ignored generated `.py` files from the working tree.
2. **Not portable.** 170 lines hardcode `C:\Users\natsa`; 583 lines hardcode this cluster's IPs and hostnames, including in core modules.
3. **Not secure by default.** Dashboard binds `0.0.0.0`, CORS is `*` with credentials, and the token guard covers at most 2 of 251 dashboard routes. The gateway (72 routes) has none.
4. **Not verified.** CI runs 6 of 72 test files on Windows only. No lint, build, or install check.

## 2. Evidence

| Area | Finding |
| --- | --- |
| Size | 920 tracked files, 672 `.py`, about 110k lines in `loom/`. `loom/clothos` is 46.6k lines |
| Monoliths | `loom/fabric/dashboard_server.py` 12.8k lines, 251 routes. `loom/clothos/agent/cli.py` 12.7k lines. `master_dashboard.html` 0.52 MB |
| Entry points | All 9 console scripts import cleanly (local venv is Python 3.14.4; classifiers stop at 3.12) |
| Build | `uv build --wheel` succeeds: 1.8 MB, 582 entries, no package data. No `MANIFEST.in`, no `package-data` |
| Name clash | Top-level package `fabric` and script `fabric` collide with the PyPI Fabric SSH library |
| Dependencies | `ray[default]` is a hard dependency. Imported but undeclared: `prompt_toolkit` (11 uses, not installed), `z3`, `cryptography`, `zmq`, `playwright`, `soundfile`, `torch`, `pyttsx3`, `pypdf`, `fitz`, `docx`, `pptx`, `pandas`, `yaml`, `webview`. `typer[all]` no longer exists as an extra |
| Real bugs | Was 22 undefined names and 1 syntax error; all resolved (`394344fb`, and the two planner files in the commit after it). `ruff --select E9,F821,F811,F823` and `compileall` now pass on `loom/` |
| Lint debt | 1034 unused imports, 936 blind `except`, 312 `try/except/pass` |
| Security | 20 `shell=True`, 3 `eval(`, 4 `exec(`, 3 `os.system(` in `loom/`. Bind defaults: `loom/cli/main.py:612`, `dashboard_server.py:12762`, `loom/gui.py:437`. CORS: `dashboard_server.py:54`, `gateway/app.py:54`. Guard: `_require_fabric_token` near `dashboard_server.py:3620` |
| Secrets | No OpenRouter, Google, Hugging Face or private-key patterns in the tree or in history. `.loom_master_token` was never committed. Key-shaped strings exist in 4 test files (`test_enclave`, `test_qct_router`, `test_torque`, `test_harness_agent`); not checked whether they are dummies |
| Tracked state | Runtime state is versioned and always dirty: `data/clothos_state.db`, `.loom_ratchet_axioms.jsonl` (2 MB), `.clothos_learned_patterns.json`, `data/deliberation_trajectory.json`, `config/hardware.json`, `cluster.json`, `loom/data/*`, `loom/.agent/STATUS.md`, `exports/`, 4 MB of `data/training/*.jsonl` |
| Platform | Windows-only calls: `powershell` in 30 files, `taskkill` 11, `CREATE_NO_WINDOW` 10, `ctypes.windll` 7, `winreg` 1. Launchers: 76 Windows scripts against 7 `.sh` |
| Root clutter | About 35 launchers, 12 Markdown docs, 10 `wcos*` files, `fibonacci_calc.py`, empty `QWEN.md`, a root `package.json` whose only dependency is `sys` |
| Docker | Not built during the audit. Copies only `loom/`, `scripts/`, `README.md`, but `pyproject.toml` needs `LICENSE` and `fabric/`, so it probably fails. Runs as root, editable install, compose requires an NVIDIA GPU |
| CI | One job, `windows-latest`, Python 3.12, 6 test files |
| Tests | 518 collected (collection alone takes 53 s). `tools/smoke_test.py` passes. The full suite did not finish in 20 minutes and was killed with no result, so the pass rate is unknown; there is no per-test timeout |
| Legal | `LICENSE` is a header, not the AGPL text. Dual licensing is offered but `CONTRIBUTING.md` has no CLA or DCO. No `SECURITY.md` or `CHANGELOG.md`. "Antigravity" (a Google product name) appears in 27 files. Version is 0.3.0 while artifacts are named v1.0.0 |

## 3. Owner decisions

The plan assumes the default unless the owner says otherwise.

| # | Decision | Default |
| --- | --- | --- |
| D1 | Distribution channel | Wheel on GitHub Releases plus a GHCR image, installed with `uv tool install` or `pipx`. PyPI later; keep `Private :: Do Not Upload` until then |
| D2 | 1.0 scope | Core: `gateway`, `fabric` dashboard, `harness` (weft), `cli`, `stitch`, `hardware`, `torque`, `models`. Everything else moves behind a `labs` extra, off by default |
| D3 | Public name | "Loom Fabric", with CLIs `loom` and `weft`. ClothOS becomes a component name |
| D4 | Training datasets in git | Move out to a release asset |
| D5 | 5 untracked WIP files in `loom/` (`clothos/planner.py`, `clothos/agent/planner_dispatch.py`, `clothos/agent/_dispatch_planner_method.py`, `hardware/discovery.py`, `hardware/runner_plan.py`) | Owner's work: do not delete. Ask before touching |

## 4. Rules for the executor

- One phase per session, on branch `release/1.0`. One commit per numbered task.
- Never read `dashboard_server.py`, `agent/cli.py` or any `.html` whole. Grep, then read a range of 60 lines or fewer.
- Edit with targeted replacements. Never rewrite a file. No summaries longer than 5 lines.
- Windows PowerShell 5.1 syntax only. Python is `.venv\Scripts\python.exe`; the venv has no `pip`, use `uv`.
- Run the gate after every task. If it fails twice on the same task, stop and report.
- Stop and ask the owner before: deleting untracked files, changing a public CLI name, touching anything in D1 to D5, or rewriting git history.
- `git rm --cached` only for untracking. Local files stay on disk.

Gate, which must stay green:

```powershell
.venv\Scripts\python.exe -m ruff check loom tests tools --select E9,F821,F811,F823
.venv\Scripts\python.exe -m compileall -q loom
.venv\Scripts\python.exe tools\smoke_test.py
.venv\Scripts\python.exe -m pytest tests -q -m "not hardware and not integration" --timeout 60
```

The first two lines pass. `--timeout` needs Phase 3.3.

## 5. Plan

### Phase 1: repository hygiene

- 1.1 Untrack every file in the "Tracked state" row and add them to `.gitignore`. Grep `tests/` for each path first; if a test needs one, copy a small fixture into `tests/fixtures/`.
- 1.2 Replace `config/hardware.json` and `cluster.json` with `*.example.json` files holding placeholder values.
- 1.3 Move root launchers into `scripts/windows/` and `scripts/unix/`. Keep one install and one start script per OS at the root. Delete exact duplicates.
- 1.4 Delete `fibonacci_calc.py`, `QWEN.md`, root `package.json`, `package-lock.json`. Move `wcos*` into `bin/`.
- 1.5 Move root Markdown, except `README`, `LICENSE`, `CONTRIBUTING`, `CREDITS` and `AGENTS`, into `docs/`. Add `docs/README.md` as an index.
- 1.6 Keep `apps/loom-react-native`, remove the duplicate `guis/react-native-app`, after diffing the two.

Done when `git status` is clean after starting the dashboard and running the gate.

### Phase 2: universal

- 2.1 Create `loom/paths.py` as the single source: `LOOM_HOME` (env, default `~/.loom`) with `state`, `data`, `logs`, `cache` beneath it. Reuse an existing helper if one exists; grep `Path.home()` first. No runtime write may land in the repo or in `site-packages`.
- 2.2 Remove all `C:\Users\natsa` references. In code use `loom.paths`; in docs use `<repo>` or `~`. Check: `git grep -i "users[\\/]natsa"` returns nothing outside `docs/RELEASE_PLAN.md`.
- 2.3 Remove hardcoded nodes. Introduce one loader, `loom/cluster_config.py`, reading `LOOM_HOME/cluster.json` and `LOOM_NODES`. The default is a single node on `127.0.0.1`; with no peers, cluster features report "no peers" and never time out. Check: `git grep -E "100\.74\.|192\.168\.|WIN-7CMAQ|skyTech"` returns nothing in `loom/`.
- 2.4 Create `loom/platform_compat.py` with `kill_process` (psutil), `no_window_kwargs`, `open_url`, `run_powershell` (raises a clear error off Windows). Route every call in the "Platform" row through it.
- 2.5 Stop assuming model tags. The default model is the configured one, else the first installed Ollama model, else a one-line error naming the fix.

Done when the gate passes on Linux in a container with no Ollama, no GPU and no `~/.loom`.

### Phase 3: correctness

- 3.1 Fix the undefined names:
  `autonomy/autonomous_daemon.py:202` Tuple; `clothos/agent/cli.py:5831,5846` logger, `:12751` socket; `clothos/desktop_server.py:178` Any; `clothos/hardware_accelerator.py:162` logger; `clothos/runtime/self_training.py:835` knowledge_items; `csp/neighborhood_mesh.py:112` Any; `fabric/moltbook_hypothesis.py:117` Tuple; `fabric/startup_manager.py:28` Optional; `genetics/compiler.py:43` and `genetics/crispr.py:87` Tuple; `gui.py:1427,1428` webbrowser, `:1892` e2; `hardware/runner_plan.py:200` Dict, Any (D5); `models/registry.py:48` ModelArchitectureProfile; `torque/scheduler.py:198,209` Any; `gateway/router.py:202` duplicate json import. Syntax error: `clothos/agent/_dispatch_planner_method.py:1` (D5).
  Most are missing imports. `knowledge_items`, `e2` and `ModelArchitectureProfile` are logic errors: read the surrounding 40 lines first.
- 3.2 Add `[tool.ruff.lint] select = ["E9","F","I"]`. Run `ruff check --fix` for F401 and I001 as one mechanical commit. Leave blind excepts for Phase 7.
- 3.3 Add `pytest-timeout` to `dev` with `timeout = 60`. Mark every test that needs a GPU, Ollama, a network or a Windows shell as `hardware` or `integration`. Tests write to `tmp_path` only.
- 3.4 Move tests off deprecated import paths (`loom.clothos.deliberation_engine`, `multimodal_synth`, `universal_file_analyzer`, `doc_parser`, `opencode_bridge`, `text_answering`).

### Phase 4: security

Use the strongest available model for this phase, or have the diff reviewed.

- 4.1 Default bind `127.0.0.1` at the three locations in the evidence table. Binding to a non-loopback address requires a token to be configured, otherwise refuse to start.
- 4.2 One auth layer for both apps: middleware that requires `Authorization: Bearer <token>` or `X-Fabric-Token` on every route except `/health`, `/api/health` and static assets. The token comes from `LOOM_MASTER_TOKEN` or `LOOM_HOME/token`, generated on first run and compared with `hmac.compare_digest`. Loopback is exempt only when `LOOM_TRUST_LOOPBACK=1`, the default for single-node use.
- 4.3 CORS: replace `*` with the dashboard's own origins plus `LOOM_CORS_ORIGINS`.
- 4.4 Review each `shell=True`, `eval`, `exec` and `os.system`. Convert to argument lists or remove. The shell-exec endpoint stays off unless `LOOM_ENABLE_REMOTE_SHELL=1`.
- 4.5 Upload and file-analysis endpoints: size cap, resolved-path containment check.
- 4.6 Add `SECURITY.md`. Confirm the key-shaped strings in the 4 test files are dummies.
- 4.7 Tests: unauthenticated non-loopback request returns 401; refusing to start on `0.0.0.0` without a token; CORS preflight from a foreign origin is rejected.

### Phase 5: packaging

- 5.1 In `pyproject.toml`: add `package-data` for `*.html, *.css, *.js, *.json, *.svg, *.s, *.ld, *.txt`; exclude `loom.artifacts*`, `loom.clothos_root*`, `loom.data*`, `loom.deliverables*`; change `typer[all]` to `typer`; set `license = "AGPL-3.0-or-later"`; read the version from `loom/__init__.py`.
- 5.2 Move the top-level `fabric/` package to `loom/ipc_fabric/` and drop the `fabric` script (D3). Keep a deprecation shim for one release.
- 5.3 Extras: `cluster` (ray), `agent` (prompt_toolkit), `docs` (pypdf, pymupdf, python-docx, python-pptx, pandas, pyyaml), `labs` (z3-solver, cryptography, pyzmq, playwright, soundfile, pyttsx3, pywebview), `all`. Every optional import gets a guarded import with a message naming the extra.
- 5.4 Add `loom doctor` (Python, ports, Ollama, GPU, token, writable `LOOM_HOME`) and `loom init`. Reuse the `weft env` code.
- 5.5 Dockerfile: copy the whole build context through a `.dockerignore`, `pip install .`, non-root user, `LOOM_HOME=/data`. In compose, make the GPU a profile, not a requirement.
- 5.6 Put the full AGPL-3.0 text in `LICENSE` and the commercial terms in `COMMERCIAL.md`. Add a DCO or CLA to `CONTRIBUTING.md`, then get legal confirmation.
- 5.7 Rename or clear the "Antigravity" references.

Done when, in a fresh venv outside the repo: `uv pip install dist\*.whl`, then `loom doctor`, `weft about`, and `loom serve` returning the dashboard HTML with status 200.

### Phase 6: CI and release

- 6.1 CI matrix: ubuntu, windows, macos on Python 3.10, 3.12, 3.14. Steps: gate, `uv build`, install the wheel into a clean venv, run the Phase 5 check.
- 6.2 Add `pip-audit` and `gitleaks` jobs.
- 6.3 Release workflow on a `v*` tag: sdist, wheel, SHA256 sums, SBOM, GitHub Release, GHCR image.
- 6.4 Add `CHANGELOG.md`. Version `1.0.0rc1`. Rewrite the README quickstart around the installed package.

### Phase 7: structural debt, after 1.0

- Split `dashboard_server.py` into `APIRouter` modules per feature, and `agent/cli.py` into commands.
- Move simulated modules into `loom.labs`.
- Replace blind excepts in core packages with typed handling and logging.

## 6. Status at 2026-12-02

Done and verified locally:

- 1.1 untracked state, 1.2 example configs.
- 3.1 all 22 undefined names and the syntax error.
- 4.1 loopback default binds, 4.2 token guard on both apps, 4.3 CORS allow-list,
  with `tests/test_security.py` covering 401, bearer and header tokens, exempt
  health, loopback trust, token file mode and origin list.
- 5.1 package data (HTML now ships), extras, declared dependencies.
- 5.5 Dockerfile and compose (GPU behind a profile), 6.1 CI matrix plus a wheel
  install job, 6.3 release workflow, 6.4 CHANGELOG, 4.6 SECURITY.md.

Still open, in priority order:

1. **2.2 and 2.3 (portability).** 170 `C:\Users\natsa` references and 583 node
   IP/hostname references remain, in `clothos/agent/cli.py`, `fabric/dashboard_server.py`,
   `gui.py` and `loom/config.py` first. This is the largest remaining blocker for
   a universal build. Do it with `loom_home()` from `loom/security.py` and one
   cluster loader.
2. **2.4 platform shims.** 30 files shell out to PowerShell, 11 call `taskkill`.
3. **5.2 name clash.** The top-level `fabric` package and script still collide
   with the PyPI Fabric SSH library.
4. **4.4 shell=True review.** 20 call sites, none in the dashboard or gateway.
5. **1.3 and 1.5 cleanup.** Launchers and root Markdown were left in place
   because desktop shortcuts reference them; moving them needs a shortcut update
   in the same change.
6. **7 structural split.** `dashboard_server.py` (12.8k lines) and `agent/cli.py`
   (12.7k lines) stay monolithic until after 1.0.

## 7. Model choice for execution

OpenRouter list prices on 2026-12-02, in dollars per million tokens, input then output. All have a 1M context window and tool calling. None was benchmarked on this repo.

| Model | Price | Use |
| --- | --- | --- |
| `~moonshotai/kimi-pro-latest` | 0.24 / 8.15 | Phases 3.1 logic errors, 4, 5 |
| `~deepseek/deepseek-pro-latest` | 0.12 / 4.40 | Alternative for the same phases at about half the output cost |
| `z-ai/glm-5.3` | 0.07 / 1.40 | Phases 2 and 3 |
| `~deepseek/deepseek-flash-latest` | 0.02 / 0.20 | Phases 1, 2.2, 3.2, 6.4: mechanical moves and replacements |

Kimi's cost is almost entirely output, about 40 times the flash model's. Run Phase 1 on the flash model first and judge the diff before committing to a model for the rest.
The local Loom models have a 32k context and are not suited to the two 12k-line files.
The key in `~/.loom/openrouter.key` was over its $50 cap when last checked.
