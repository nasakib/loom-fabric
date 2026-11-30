"""
Refactor tools (`tools/refactor/__init__.py`).
==============================================

Driver scripts that perform the structural moves described in
``docs/architecture/MAP.md``.  Each entry point is *idempotent*: re-running
it on an already-migrated tree is a no-op.

Always run with ``--dry-run`` first, then ``--yes`` to commit.
"""
from __future__ import annotations
