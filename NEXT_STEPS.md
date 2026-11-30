# NEXT_STEPS - `loom-fabric`

> Running document. Update it when you finish something, not when you remember.
> **Last updated:** 2026-11-30

---

## Status

- **Phase:** v0.3 refactor complete and under review on PR #2.
- **Health:** `pytest tests` -> **417 passed, 0 failed**; `tools/smoke_test.py` -> OK.
- **Layout:** sub-package split (`clothos` 12, `si` 7), base-16 radix default,
  lazy compatibility facades, runtime-state prune (~1.4 GB reclaimed).
- **CI:** `.github/workflows/core-tests.yml` runs the hermetic core on Windows.

## Done recently

- Green suite: fixed the post-split circular imports and the `parents[2]` root-depth
  regression across moved modules.
- Removed the shared master token from source; `loom.security.get_master_token()`
  now resolves `LOOM_MASTER_TOKEN`, `.loom_master_token`, or `~/.loom/master_token`.
- Isolated desktop/startup and sovereign-runtime tests from machine state.
- Version bumped to **0.3.0** across `pyproject.toml` and `loom.*.__version__`.

## Next

1. Merge PR #2 and tag `v0.3.0`.
2. Rotate the fabric token on the running gateway/worker processes and restart
   them with `LOOM_MASTER_TOKEN` (the old value was public and is compromised).
3. Provision real model assets: GGUF weights in `loom/clothos_root/models/` and
   `all-MiniLM-L6-v2.onnx` in `loom/clothos_root/embeddings/` (the hashed
   fallback is deterministic but not semantic).
4. Add hardware-marked tests / a GPU runner before expanding CI past the
   hermetic core set.
5. Re-run `python -m tools.clean_runtime_state --include-hidden --yes` after
   stopping the 24/7 worker to reap the locked SQLite ledger.
