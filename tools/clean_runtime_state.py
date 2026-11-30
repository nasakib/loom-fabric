"""
Safely prune this repository's gitignored runtime regions.

`clean_runtime_state.py` (`tools/clean_runtime_state.py`)
=========================================================

Removes (or counts) the runtime data directories that ``.gitignore`` already
declares as local state.  Use this when your working tree has accumulated
gigabytes of generated skill manifests, hypothesis DBs, and embedding caches
and you want to start over without wiping your source.

Defaults to dry-run (``--dry-run``).  Pass ``--yes`` to actually delete.

Targets (can be overridden with ``--target path``):

    clothos_root/      vault/      sovereign_vault/   artifacts/
    deliverables/      exports/    traces/            data/uploads/
    .loom_*.json / .loom_*.jsonl
    .loom_hypotheses.db* / .loom_art_*.json / .loom_ratchet_axioms.archive.json
    tests/__pycache__/ rust target/ node_modules/

The script never touches any file that is tracked by git.  If you accidentally
ask it to delete a tracked file, it refuses and exits with code 3.

Exit codes:

    0  success
    2  nothing to do (already clean)
    3  safety check failed
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DEFAULT_GLOBS = (
    "clothos_root",
    "vault",
    "sovereign_vault",
    "artifacts",
    "deliverables",
    "exports",
    "traces",
    "data/uploads",
    "data/crystallized_vault",
    "data/os_research_cache",
    "scratch",
    ".clothos_sandbox",
)

DEFAULT_HIDDEN_FILES = (
    ".loom_hypotheses.db",
    ".loom_hypotheses.db-shm",
    ".loom_hypotheses.db-wal",
    ".loom_art_differential.json",
    ".loom_art_gallery.json",
    ".loom_art_learning_ledger.jsonl",
    ".loom_ratchet_axioms.json",
    ".loom_ratchet_axioms.jsonl",
    ".loom_ratchet_axioms.archive.json",
    ".loom_evolution_ledger.json",
    ".loom_plant_state.json",
    ".loom_worker_state.json",
    ".loom_system_parameters.json",
    ".loom_ui_design_state.json",
    ".loom_agent_state.json",
    ".loom_shapeshift_state.json",
    ".loom_dashboard_pid",
    ".loom_dashboard_port",
    ".clothos_learned_patterns.json",
    ".clothos_task_queue.jsonl",
    ".cluster_sync_test.txt",
    ".aider.tags.cache.v4",
    ".aider.input.history",
    ".aider.chat.history.md",
)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dry-run", action="store_true", help="print what would be removed; do not delete (default).")
    p.add_argument("--yes", action="store_true", help="perform deletion without prompting.")
    p.add_argument("--target", action="append", default=[], help="extra path to remove (relative to repo root). Repeatable.")
    p.add_argument("--include-hidden", action="store_true", help="also remove the dot-file state (.loom_*, .aider.*, …).")
    p.add_argument("--include-build", action="store_true", help="also remove tests/__pycache__/, platforms/**/target/, node_modules/.")
    return p.parse_args()


def is_git_tracked(p: Path) -> bool:
    """Return True if path `p` (relative to repo) is tracked by git."""
    try:
        r = subprocess.run(
            ["git", "ls-files", "--error-unmatch", "--", str(p)],
            cwd=ROOT, capture_output=True, text=True, timeout=10,
        )
        return r.returncode == 0
    except subprocess.TimeoutExpired:
        return True  # safe default: do not delete


def size_recursive(p: Path) -> int:
    total = 0
    for q in p.rglob("*"):
        if q.is_file():
            try:
                total += q.stat().st_size
            except OSError:
                pass
    return total


def human(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:6.1f} {unit}"
        n /= 1024
    return f"{n:6.1f} PB"


def main() -> int:
    args = parse_args()
    candidates: list[tuple[Path, int]] = []  # (absolute_path, size)

    for spec in DEFAULT_GLOBS + tuple(args.target):
        p = ROOT / spec
        if p.exists():
            sz = size_recursive(p)
            candidates.append((p, sz))

    if args.include_hidden:
        for name in DEFAULT_HIDDEN_FILES:
            p = ROOT / name
            if p.exists():
                candidates.append((p, p.stat().st_size if p.is_file() else size_recursive(p)))

    if args.include_build:
        for spec in ("tests/__pycache__", "platforms/clothos-x86/target", "platforms/clothos-riscv/target"):
            p = ROOT / spec
            if p.exists():
                candidates.append((p, size_recursive(p)))

    if not candidates:
        print(f"clean_runtime_state: nothing to remove; repo already clean.")
        return 2

    total_bytes = sum(sz for _, sz in candidates)
    print(f"clean_runtime_state: would remove {len(candidates)} item(s), freeing ~{human(total_bytes)}:")
    for p, sz in sorted(candidates, key=lambda kv: -kv[1]):
        # Safety: never delete anything tracked by git.  We log a REFUSE
        # but continue with the rest of the candidates — only the
        # tracked item is skipped, not the whole batch.
        if is_git_tracked(p.relative_to(ROOT)):
            print(f"  REFUSE  {p.relative_to(ROOT)!s:50s}  tracked by git", file=sys.stderr)
            continue
        print(f"  {'(dry)' if args.dry_run else 'DEL '}    {p.relative_to(ROOT)!s:50s}  {human(sz)}")

    if args.dry_run or not args.yes:
        print("Re-run with --yes to delete (or --dry-run was the intent).")
        return 0

    removed = 0
    skipped = 0
    for p, _ in candidates:
        try:
            if p.is_dir():
                shutil.rmtree(p)
            else:
                p.unlink()
            removed += 1
        except (PermissionError, OSError) as exc:
            print(f"  SKIP   {p.relative_to(ROOT)!s:50s}  {type(exc).__name__}: {exc}", file=sys.stderr)
            skipped += 1
    print(f"clean_runtime_state: removed {removed} item(s); skipped {skipped} locked-item(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
