# NEXT_STEPS - `loom-fabric`

> Running document. Update it when you finish something, not when you remember.
> **Last updated:** 2026-11-30

---

## Status

- **Release:** **v0.3.0** merged to `master` (PR #2, merge commit `98d441fe`).
- **Health:** `pytest tests` -> **417 passed, 0 failed**; `tools/smoke_test.py` -> OK.
- **CI:** `.github/workflows/core-tests.yml` is green on Windows; it runs the
  smoke test plus the hermetic core subset (38 tests).
- **Runtime assets:** real GGUF weights + ONNX MiniLM embeddings provisioned
  under `loom/clothos_root/` (gitignored).

## Done recently

- Merged the v0.3.0 refactor and tagged `v0.3.0`.
- Green suite: fixed the post-split circular imports and the `parents[2]`
  root-depth regression across moved modules.
- Removed the shared master token from source; `loom.security.get_master_token()`
  resolves `LOOM_MASTER_TOKEN`, `.loom_master_token`, or `~/.loom/master_token`.
- Rotated the token and restarted the :8087 dashboard with the new value.
- Provisioned real model assets with `tools/fetch_model_assets.py`; ONNX MiniLM
  embeddings are live (384-d, L2-normalized).

## Next

1. Restart any other long-lived worker (24/7 compute, gateway) with the rotated
   token when it is next started; the old public value remains in git history
   and must stay revoked.
2. Add `hardware`-marked tests and a self-hosted GPU runner before expanding CI
   past the hermetic core set.
3. Re-run `python -m tools.clean_runtime_state --include-hidden --yes` after
   stopping the 24/7 worker to reap the locked SQLite ledger.
4. Re-fetch or update model assets with
   `python tools/fetch_model_assets.py --check` after a machine rebuild.
