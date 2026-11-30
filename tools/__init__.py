"""
Tools (`tools/__init__.py`).
============================

Operator-facing Python programs for this repository.

Sub-modules:

- :mod:`tools.clean_runtime_state` — safely prune ``clothos_root/``, ``vault/``,
  ``.loom_*`` and other gitignored runtime regions.
- :mod:`tools.refactor.migrate` — idempotent structural migration of the
  source tree (sub-package splits, radix move, deprecation shims).

Conventions:

- Every tool supports ``--dry-run`` to print what it would change without
  touching the filesystem.
- Every tool logs to ``stderr``; only final ``OK`` lines go to ``stdout``
  so callers can pipe.
- Every tool that deletes anything asks for confirmation per batch unless
  invoked with ``--yes``.
"""
from __future__ import annotations
