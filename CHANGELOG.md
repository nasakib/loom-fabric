# Changelog

All notable changes to Loom Fabric. Format follows Keep a Changelog; the project
uses semantic versioning. Until 1.0 the minor number may break compatibility.

## 1.0.0rc1 — 2026-12-03

### Added
- Token guard for the dashboard and gateway: loopback is trusted, remote clients
  need `Authorization: Bearer` or `X-Fabric-Token` (`loom/security.py`).
- `LOOM_HOME` state directory, `LOOM_MASTER_TOKEN`, `LOOM_CORS_ORIGINS`,
  `LOOM_TRUST_LOOPBACK` settings.
- Package extras `docs` and `labs`; distribution metadata now ships dashboard
  HTML/CSS/JS instead of dropping it.
- CI matrix across Ubuntu, Windows and macOS on Python 3.10 and 3.12, plus a wheel
  install job and a tagged release workflow with checksums, SBOM and a GHCR image.
- `loom/autostart.py`: clients can start and health-check the fabric on demand.
- `loom/eval`: generated held-out suites, deterministic scoring, model comparison
  and IDS metrics.
- `loom/redteam`: explicitly scoped, audited lab-network rehearsal.
- `/metrics` on the gateway and dashboard, and a cross-platform process/shell layer.
- `docs/RELEASE_PLAN.md`, `docs/PORTABILITY.md`, `docs/UX.md` and `docs/EVAL.md`.

### Changed
- Default bind is `127.0.0.1` for `loom serve`, the dashboard entrypoint and the
  GUI launcher. Binding a public address prints a token hint and creates
  `$LOOM_HOME/master_token`.
- CORS allow-list replaces `*` with credentials.
- `typer[all]` becomes `typer`; `prompt-toolkit` and `pytest-timeout` declared.

### Fixed
- 22 undefined names and one module-level indentation error removed from `loom/`.
- `loom.gui` error path raised `NameError` because it captured an unbound
  exception name in a deferred closure.
- `loom.models.registry` referenced a class it imported only inside the function.
- Node discovery no longer fabricates GPUs, VRAM, platforms or online ports.
- Dashboard cold imports are substantially faster; telemetry starts on first use.
- All executable `shell=True` call sites were removed.
- Arbitrary Python execution is disabled unless explicitly enabled.

### Removed
- Runtime state (databases, ledgers, trajectories, datasets, exports) and
  `loom/artifacts` are no longer versioned; see `docs/RELEASE_PLAN.md`.
- The duplicate top-level `fabric` package and stale launchers/diagnostic scripts
  were removed; the full AGPL-3.0 text is included in `LICENSE`.

## 0.3.0
- Gateway, dashboard, weft harness, hardware probing and the 24/7 worker.
