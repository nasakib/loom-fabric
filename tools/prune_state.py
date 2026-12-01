"""Prunes redundant ClothOS runtime state.

Default is a dry run. With --apply it:

1. backs up the SQLite database (unless --no-backup),
2. removes older deliverables whose content hash already appeared,
3. keeps at most --keep-deliverables distinct deliverables (newest first),
4. checkpoints the WAL and VACUUMs the database,
5. optionally removes duplicate markdown snapshots under deliverables/.

Usage:
    python tools/prune_state.py
    python tools/prune_state.py --apply
    python tools/prune_state.py --apply --keep-deliverables 500 --files
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sqlite3
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / ".loom_hypotheses.db"
BACKUP_DIR = ROOT / ".loom_backups"


def _hash(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def prune_deliverables(conn: sqlite3.Connection, keep: int, apply: bool) -> dict:
    """Deletes superseded duplicate deliverables; returns counts."""
    cursor = conn.execute("SELECT id, content FROM deliverables ORDER BY id ASC")
    newest_for_hash: dict[str, int] = {}
    superseded: list[int] = []
    total = 0
    for row in cursor:
        total += 1
        row_id = int(row["id"])
        digest = _hash(row["content"])
        previous = newest_for_hash.get(digest)
        if previous is not None:
            superseded.append(previous)
        newest_for_hash[digest] = row_id

    distinct = sorted(newest_for_hash.values(), reverse=True)
    over_cap = distinct[keep:] if len(distinct) > keep else []
    to_delete = sorted(set(superseded) | set(over_cap))
    if apply and to_delete:
        for start in range(0, len(to_delete), 500):
            chunk = to_delete[start : start + 500]
            placeholders = ",".join("?" * len(chunk))
            conn.execute(f"DELETE FROM deliverables WHERE id IN ({placeholders})", chunk)
        conn.commit()
    return {
        "total": total,
        "distinct": len(newest_for_hash),
        "superseded": len(set(superseded)),
        "over_cap": len(over_cap),
        "deleted": len(to_delete),
        "remaining": total - len(to_delete),
    }


def dedupe_markdown(directory: Path, keep: int, apply: bool) -> dict:
    """Removes byte-identical DELIVERABLE_*.md snapshots, keeping the newest."""
    groups: dict[str, list[Path]] = defaultdict(list)
    for path in sorted(directory.glob("DELIVERABLE_*.md")):
        groups[_hash(path.read_text(encoding="utf-8", errors="replace"))].append(path)
    removed = []
    kept = 0
    for files in groups.values():
        files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        kept += 1
        for extra in files[1:]:
            removed.append(extra)
    # Cap the number of distinct snapshots by age.
    distinct_files = sorted(
        (files[0] for files in groups.values()), key=lambda p: p.stat().st_mtime, reverse=True
    )
    for extra in distinct_files[keep:]:
        removed.append(extra)
    if apply:
        for path in removed:
            path.unlink(missing_ok=True)
    return {"distinct": kept, "removed": len(removed)}


def backup_database(db: Path) -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    target = BACKUP_DIR / f"hypotheses-{datetime.now():%Y%m%d-%H%M%S}.db"
    source = sqlite3.connect(db)
    destination = sqlite3.connect(target)
    try:
        source.backup(destination)
    finally:
        destination.close()
        source.close()
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="actually delete (default: dry run)")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--keep-deliverables", type=int, default=500)
    parser.add_argument("--files", action="store_true", help="also dedupe deliverables/*.md")
    parser.add_argument("--keep-files", type=int, default=200)
    parser.add_argument("--no-backup", action="store_true")
    args = parser.parse_args(argv)

    if not args.db.exists():
        print(f"database not found: {args.db}", file=sys.stderr)
        return 2
    if args.keep_deliverables < 1:
        print("--keep-deliverables must be >= 1", file=sys.stderr)
        return 2

    if args.apply and not args.no_backup:
        target = backup_database(args.db)
        print(f"backup: {target} ({target.stat().st_size / 1e6:.1f} MB)")

    conn = sqlite3.connect(args.db, timeout=60)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 60000")
    try:
        report = prune_deliverables(conn, args.keep_deliverables, args.apply)
        print(
            "deliverables: "
            f"total={report['total']} distinct={report['distinct']} "
            f"superseded={report['superseded']} over_cap={report['over_cap']} "
            f"deleted={report['deleted']} remaining={report['remaining']}"
        )
        if args.files:
            file_report = dedupe_markdown(ROOT / "deliverables", args.keep_files, args.apply)
            print(f"markdown snapshots: distinct={file_report['distinct']} removed={file_report['removed']}")

        if args.apply:
            start = time.time()
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            conn.execute("VACUUM")
            conn.commit()
            print(f"checkpoint+vacuum: {time.time() - start:.1f}s")
            sizes = {suffix: args.db.with_name(args.db.name + suffix) for suffix in ("", "-wal", "-shm")}
            for label, path in sizes.items():
                if path.exists():
                    print(f"{path.name}: {path.stat().st_size / 1e6:.1f} MB")
    finally:
        conn.close()

    if not args.apply:
        print("\ndry run: re-run with --apply to delete")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
