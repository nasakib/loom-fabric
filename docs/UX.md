# UX specification: one product, no operator

Principle: the user opens one thing. The fabric is an implementation detail that
starts itself, on demand, and reports through one surface. Nothing here asks the
user to know a port, a node name or a subsystem name.

## 1. Entry points collapse to one

`loom` is the product. Everything else is a mode or a one-release alias.

| Today | After | Notes |
| --- | --- | --- |
| `loom` / `fabric` | `loom` | `fabric` script is dropped (PyPI name clash) |
| `weft`, `loomagent` | `loom code` | weft is the implementation of the coding mode |
| `clothos-agent` | `loom agent` | interactive agent mode |
| `clothos` | `loom` | bare `loom` opens the status window, starting the fabric if needed |
| `clothsh` | `loom sh` | kernel shell, Windows only |
| `loomcode`, `loom-opencode` | `loom code --opencode` | OpenCode integration as an alternate coder |
| `clothos-opencode`, `clothos-unified` | internal | not user-facing |

Aliases print one line the first time they are used ("`weft` is now
`loom code`") and keep working for one minor release.

## 2. Auto-start: the program knows

There is no "start the network" step. Every client entry point calls
`loom.autostart.ensure_fabric()` before it does anything else.

Contract:

1. Read `$LOOM_HOME/fabric.json` — `{port, pid, started_at, version, log}`.
2. Probe `GET /health` with a 300 ms timeout. Healthy → return, silently.
3. Not healthy → check whether the recorded pid is alive. If not, start the
   server detached, wait up to 20 s for `/health`, then write the state file.
4. Port busy by something else, or the recorded port is unusable → pick the next
   free port, start there, record it. The user is never told a port number unless
   they ask.
5. Start failure → one actionable line: what failed, where the log is, and the
   command to see it. Never a traceback as the first thing the user sees.
6. Crash loop (three failed starts in a row) → stop retrying, surface the last 20
   log lines in the window.

The user-visible output is one line at most: `Fabric started on :8087`.
`--quiet` suppresses even that.

## 3. One status surface

A tray/menu-bar icon plus one window. Not a Task Manager section, not an OS
monitor plugin: those are closed on Windows and macOS and only partly open on
KDE, and none of them is where anyone looks to check on an app.

Window layout, top to bottom:

1. Status line: `Running · 2 clients · pid 4120`, or `Stopped`, or `Problem`.
2. **GPUs** — one row per device: name, VRAM used, utilisation, temperature.
3. **Fabric** — requests in flight, tokens/sec, queue depth, node count, uptime.
4. Actions: `Open coder`, `Copy endpoint`, `Stop`.

The tray icon carries the same status as a colour: green running, grey stopped,
amber degraded. The menu offers `Start`, `Stop`, `Open window`, `Quit`.

Rules:

- Every number shown must be measured. A fabricated VRAM figure is worse than no
  panel; `loom/fabric/discovery/nodes.py` must stop inventing nodes before this
  surface ships.
- No number on screen without a unit and a timestamp.
- The window is the source of truth; the dashboard is a detail view behind it.

## 4. First run: thirty seconds

1. `loom` — the fabric starts itself; the window appears with a spinner.
2. Hardware check: GPUs listed as detected, or "CPU only" with no scary language.
3. Model check: if none installed, one button `Get a model` with the size shown.
4. One working prompt, pre-filled, that runs against the local model.
5. Nothing is downloaded or written outside `$LOOM_HOME` without saying so.

If step 2 or 3 fails, the window stays usable and explains the single next action.

## 5. Error states

| State | Message | Action offered |
| --- | --- | --- |
| No GPU | "Running on CPU. Inference will be slow." | `Why?` |
| No model | "No models installed." | `Get a model` |
| Port taken | silent (auto-picked) | none |
| Stale state file | silent (respawn) | none |
| Start failure | "Fabric did not start. Log: <path>" | `Open log`, `Retry` |
| Crash loop | "Fabric keeps stopping." + log tail | `Open log`, `Reset` |
| Token missing on remote bind | "Remote access needs a token." | `Show token path` |

## 6. What this changes in the code

1. `loom/autostart.py` — the contract in section 2, with the state file.
2. `loom up|status|stop` — thin commands over the same module.
3. Console scripts: add `loom` modes, keep aliases, drop `fabric`.
4. Status window reads GPU rows from `loom/stitch` and fabric rows from `/metrics`.
5. Delete the fabricated discovery module rather than port it.

Dashboard, GUI and Tk interfaces become views of the same state, never separate
products.
