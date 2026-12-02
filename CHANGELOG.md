# Changelog

All notable changes to Loom Fabric. Format follows Keep a Changelog; the project
uses semantic versioning. Until 1.0 the minor number may break compatibility.

## Unreleased — 1.0.0rc1

### Added
- Token guard for the dashboard and gateway: loopback is trusted, remote clients
  need `Authorization: Bearer` or `X-Fabric-Token` (`loom/security.py`).
- `LOOM_HOME` state directory, `LOOM_MASTER_TOKEN`, `LOOM_CORS_ORIGINS`,
  `LOOM_TRUST_LOOPBACK` settings.
- Package extras `docs` and `labs`; distribution metadata now ships dashboard
  HTML/CSS/JS instead of dropping it.
- CI matrix across Ubuntu and Windows on Python 3.10 and 3.12, plus a wheel
  install job and a tagged release workflow with checksums, SBOM and a GHCR image.
- `docs/RELEASE_PLAN.md` audit and phased plan.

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

### Removed
- Runtime state (databases, ledgers, trajectories, datasets, exports) and
  `loom/artifacts` are no longer versioned; see `docs/RELEASE_PLAN.md`.

## 0.3.0
- Gateway, dashboard, weft harness, hardware probing and the 24/7 worker.
