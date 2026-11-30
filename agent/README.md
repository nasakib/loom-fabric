# Agent Control Plane (`agent/`)

This directory was formerly `.agent/` (a hidden control-plane directory).
It is now a *visible*, first-class directory at the repository root, so the
controls described here are discoverable to anyone reading the tree.

## What this directory owns

* **`STATUS.md`** — auto-generated snapshot of cluster health, autonomous
  engine cycles, hypothesis counts, GPU mesh state, and live DAG critical
  path. Updated nightly by the autonomous agent and refreshed on demand by
  `python -m loom.cli.main status`.
* **`DIRECTIVES.md`** — chronological archive of architectural decisions
  (`AD-001` … `AD-NN`) executed during the development of the system. Each
  AD explains its intent, success criteria, and follow-up. Write a new AD
  here only if the change is broad enough to merit a project-wide decision;
  small refactors go through normal PR review instead.
* **`apply_signals_to_*.py`** — small utilities that propagate signals
  computed by the clothos signal engine into GUI / art / dashboard surfaces.

## Conventions

* Scripts here are *operator-facing*. Migrations and day-2 operations belong
  under `scripts/ops/` instead.
* Anything that mutates `STATUS.md` programmatically MUST end with a
  `loom.runtime.status_emitter.write_status(...)` call so the schema stays
  consistent.
* This directory's contents are **gitignored at the runtime-state level**;
  only the canonical layout (`.md`, `.py`, JSON schema files) is tracked.

## Renamed from `.agent/`

The old `.agent/` directory at the repository root is now a thin shim:

```
.agent/STATUS.md      -> agent/STATUS.md        (filesystem link or copy)
.agent/DIRECTIVES.md  -> agent/DIRECTIVES.md
```

`STATUS.md` and `DIRECTIVES.md` may live at either location during the
transition window; in CI and the autonomous worker, only `agent/` is
read. After `loom 0.5` the `.agent` path will be removed entirely.
