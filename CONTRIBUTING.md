# Contributing to `loom-fabric` (ClothOS · Loom · Stitch · Torque)

> **Audience:** Engineers and AI agents contributing to this repository.
> **Read order:** this file → `AGENTS.md` (math & routing axioms) → `DEVELOPER.md` (7-layer model & four constitutional laws) → `docs/architecture/MAP.md` (which package owns what) → `docs/STYLE.md` (code style).
> **Time to read fully:** ~25 minutes. Time saved afterwards: hours per week.

---

## 1. Setup

```powershell
# One-time
git clone https://github.com/nasakib/loom-fabric.git
cd loom-fabric
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"

# Daily
pytest tests/unit                           # fast loop
pytest tests/unit tests/integration         # pre-commit
pytest                                      # full suite (heavy)
```

If you only want the lightweight build (no HeavyOps servers):

```powershell
pip install -e ".[dev]"
python -c "import loom, loom.clothos, loom.fabric, loom.si; print('OK')"
```

Successful import of the four top‑level modules = correct setup.

---

## 2. Day‑to‑day workflow

1. **Find a target module** with `docs/architecture/MAP.md` — it tells you which sub‑package owns the concern.
2. **Read the surrounding `__init__.py`** — it lists what is exported and what is *not* exported (a wrong import path is the #1 cause of round‑trips in this codebase).
3. **Pick a layer**: strict directed dependencies, see `docs/STYLE.md §6`. If you can't draw the dependency arrow on a napkin, don't write the import.
4. **Write the module** with the conventions in `docs/STYLE.md`.
5. **Write the test**.
6. **Run the smoke test**:
   ```powershell
   python -c "from loom.<pkg>.<new_symbol> import <X>; print(<X>)"
   pytest tests/unit/<pkg> -x
   ```
7. **Open a PR**. CI runs `ruff`, `pytest`, the contract suite, and the deprecation audit (a count of `DeprecationWarning` events must trend down).

---

## 3. Where things go

| You want to add… | Put it in… | Why |
| --- | --- | --- |
| A new Pydantic schema | top of `loom/types.py` or the `*.pydantic` submodule of the owning package | Schemas cross layer boundaries; central placement prevents circular schema imports. |
| A new HAL / driver abstraction | `loom/clothos/drivers/<vendor>_driver.py` | Driver contract is uniform. |
| A new Ring level or capability wrapper | `loom/clothos/sdk/` | SDK is the public surface for humans and agents. |
| A new analytical signal / rotary embedding | `loom/math/` or `loom/radix/<family>/` | Pure functions only; no side effects. |
| A new FastAPI route | `loom/gateway/` (component) **and** `loom/fabric/dashboard/` (wiring) | If you bypass `gateway/`, the route is private and won't be in the OpenAPI spec. |
| A new MCP server | `servers/<name>/` | One package per server. Module name = server name. |
| A new GUI element | `apps/loom-gui/web/` (HTML/JS) **or** `apps/loom-gui/native/` (TS/React Native) | All GUI assets live under one tree. |
| A new Rust kernel | `platforms/clothos-<arch>/` | Per‑architecture crate layout. |
| A new ops script | `scripts/ops/` (cluster‑wide) **or** `scripts/dev/` (engineer's toolbox) | If it is used by users, also wrap it via `pyproject.toml [project.scripts]`. |
| A new control‑plane script | `agent/` | API is documented in `agent/README.md`. |
| A test fixture | `tests/conftest.py` (top‑level) **or** `tests/<pkg>/conftest.py` (package‑level) | Common fixtures are global; package‑specific stay local. |

---

## 4. The 7 rules you cannot break

These are enforced in code review. PRs that violate are reverted.

1. **Unidirectional dependency flow.** A higher layer may import from a lower layer; never vice versa. See `STYLE.md §6` and `DEVELOPER.md §1`.
2. **`@ring(P*)` on every public function or none.** If you can't justify a ring, write `P5_MAINTENANCE`. If you do, you must enforce the latency budget in tests.
3. **No `print` in library code.** Use `logging.getLogger(__name__)`. CLI scripts may use `rich` or `print`.
4. **Every LoomSettings access goes through `get_settings()`.** Never `import settings` from another module. (`settings` is a module‑level singleton imported as `from loom.config import settings` only inside `loom.config` itself.)
5. **Pydantic models are `frozen=True`** unless there's a measured reason to mutate. Mutation breaks contract invariants across processes.
6. **Public symbols have `__all__`.** Anything not in `__all__` is private, even if its name doesn't start with `_`.
7. **Backwards‑compat shims emit `DeprecationWarning`.** When you move a symbol, leave the old path alive for one minor release. See `STYLE.md §10`.

---

## 5. Console scripts (the entry‑point surface)

`pyproject.toml [project.scripts]` defines these, in priority order:

| Command | Module | Purpose |
| --- | --- | --- |
| `clothos` | `loom.cli.main:app` | Primary launcher (CLI subcommands, see `loom.cli.main`) |
| `loom` | `loom.cli.main:app` | Same as `clothos`, preserved for back‑compat |
| `fabric` | `loom.cli.main:app` | Same, for "fabric‑native" workflows |
| `clothsh` | `loom.clothos.shell:main` | ClothOS interactive shell |
| `clothos-agent` | `loom.clothos.agent_cli:main` | Agent CLI operating against the current workspace |
| `clothos-opencode` | `loom.clothos.opencode_bridge:main` | Bridge into the OpenCode IDE backend |
| `clothos-unified` | `runtime:serve` (planned) | Single‑call gateway start on `:8087` |

**Add a new console script** by editing `pyproject.toml` only. Don't drop a top‑level launcher that bypasses the CLI: every launcher that lives in the repo root maps to a Python module that already exposes a console script. If your entry point doesn't, the CLI is the one missing.

### Canonical launcher shims (`scripts/entry_points/`)

There are exactly six shim files:

| OS | Files |
| --- | --- |
| Windows | `clothos.bat`, `clothos.ps1`, `clothos.cmd` |
| Linux/macOS | `clothos.sh` |
| Anywhere | `clothos.py` (calls `python -m loom.cli.main`) |

If a launcher's name doesn't appear above, it is a legacy artifact. The migration driver in `tools/refactor/migrate.py` collapses the previous 40 launchers into these six; the previous names are preserved in `scripts/entry_points/legacy/` with deprecation notices pointing to their canonical replacement.

---

## 6. Run tests, lint, contract

```powershell
pytest tests/unit -x                        # unit
pytest tests/integration -x                # cluster fakes
pytest tests/contract                      # public API locked
ruff check loom/ tests/ servers/ apps/ tools/
ruff format loom/ tests/ servers/ apps/ tools/
```

If you touched the public HTTP surface, run `pytest tests/contract -x` and ensure schemas match. CI will fail on a contract drift.

---

## 7. When you finish a feature

1. `agent/STATUS.md` and `agent/DIRECTIVES.md` are auto‑updated by the autonomous worker. Don't hand‑edit them; document ADs in `docs/research/` instead.
2. Open a PR. Title format: `[<package>] <one‑line>` (e.g. `[clothos/kernel] add Walsh‑Hadamard allocator`).
3. The PR template includes: which package, which layer, which axioms touched, which tests added.
4. Auto‑labels apply (`agent-package: clothos`, `layer: 1-microkernel`, …).

---

## 8. Maintenance playbook (for ops scripts)

These are the *only* safe places to put operations:

| Use case | Script |
| --- | --- |
| Install ClothOS on a fresh node | `scripts/ops/install_{windows,linux,macos}.{ps1,sh}` |
| Bootstrap a cluster | `scripts/ops/bootstrap_cluster.{py,sh,ps1}` |
| Probe cluster hardware | `scripts/ops/probe_cluster.py` |
| Run health check | `loom.cli.main:app status` |
| Sync a single skill pool | `loom.cli.main:app skills sync` |
| State persistence | `python -m loom.cli.main state prune` |

Anything that ends up in `scripts/legacy_launchers/` or `scripts/debug/` is *expected to break* and should be fixed upstream or marked deprecated. After a refactor wave, those directories are emptied.

---

## 9. Onboarding checklist for a new engineer / agent

- [ ] Read `AGENTS.md` (math axioms).
- [ ] Read `DEVELOPER.md` (7‑layer model, four constitutional laws).
- [ ] Read `docs/architecture/MAP.md` (package ownership).
- [ ] Skim `docs/STYLE.md` (code style).
- [ ] Run `pytest tests/unit -x` locally. All green? You're set up.
- [ ] Pick a `loom/<pkg>/` directory. Open `__init__.py`. That is your map.
- [ ] Make a tiny change. Open a PR. Tag layer + package.
- [ ] Done.

That's it. Welcome.
