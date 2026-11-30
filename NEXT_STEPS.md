# NEXT_STEPS - `loom-fabric`

> Running document. Update it when you finish something, not when you remember.
> **Last updated:** 2026-11-30

---

## Status

- **Release:** **v0.3.0** merged to `master` (PR #2, merge commit `98d441fe`).
- **Health:** `pytest tests` -> **417 passed, 0 failed**; `tools/smoke_test.py` -> OK.
- **CI:** `.github/workflows/core-tests.yml` is green on Windows; it runs the
  smoke test plus the hermetic core subset (38 tests).
- **Layout:** sub-package split (`clothos` 12, `si` 7), base-16 radix default,
  lazy compatibility facades, runtime-state prune (~1.4 GB reclaimed).

## Done recently

- Merged the v0.3.0 refactor and tagged `v0.3.0`.
- Green suite: fixed the post-split circular imports and the `parents[2]`
  root-depth regression across moved modules.
- Removed the shared master token from source; `loom.security.get_master_token()`
  resolves `LOOM_MASTER_TOKEN`, `.loom_master_token`, or `~/.loom/master_token`.
- Isolated desktop/startup, sovereign-runtime, OpenCL, and evolution-audit tests
  from machine state.

## Next

1. **Rotate the fabric token on the running services.** A fresh token is already
   in `.loom_master_token` / `LOOM_MASTER_TOKEN`; restart the gateway and 24/7
   worker so the old public value stops being accepted.
2. Provision real model assets: GGUF weights in `loom/clothos_root/models/` and
   `all-MiniLM-L6-v2.onnx` in `loom/clothos_root/embeddings/` (the hashed
   fallback is deterministic but not semantic).
3. Add `hardware`-marked tests and a self-hosted GPU runner before expanding CI
   past the hermetic core set.
4. Re-run `python -m tools.clean_runtime_state --include-hidden --yes` after
   stopping the 24/7 worker to reap the locked SQLite ledger.
