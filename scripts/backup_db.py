"""Safe SQLite backup for YEDBot.

Uses the SQLite backup API to copy a live database, checks the copy, deletes
old backups, and optionally copies the backup to another folder.

Examples:
    python scripts/backup_db.py
    python scripts/backup_db.py --keep-days 14 --copy-to "D:/Backups/yedbot"
"""

from __future__ import annotations

import argparse
import os
import shutil
import sqlite3
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKUP_PREFIX = "yedbot_"
BACKUP_SUFFIX = ".db"
DEFAULT_KEEP_DAYS = 14


def prune_backups(folder: Path, keep_days: int) -> list[Path]:
    """Delete backups older than keep_days. Returns the deleted paths."""
    if keep_days < 1:
        return []
    cutoff = time.time() - keep_days * 86400
    removed: list[Path] = []
    for path in sorted(Path(folder).glob(f"{BACKUP_PREFIX}*{BACKUP_SUFFIX}")):
        try:
            if path.stat().st_mtime < cutoff:
                path.unlink()
                removed.append(path)
        except OSError:
            pass
    return removed


def backup_database(
    db_path: Path,
    out_dir: Path,
    keep_days: int = DEFAULT_KEEP_DAYS,
    copy_to: Path | None = None,
) -> Path:
    """Make one safe backup and return its path."""
    db_path = Path(db_path)
    if not db_path.is_file():
        raise FileNotFoundError(f"database not found: {db_path}")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    final = out_dir / f"{BACKUP_PREFIX}{stamp}{BACKUP_SUFFIX}"
    counter = 1
    while final.exists():
        final = out_dir / f"{BACKUP_PREFIX}{stamp}_{counter}{BACKUP_SUFFIX}"
        counter += 1
    tmp = final.with_name(final.name + ".tmp")
    if tmp.exists():
        tmp.unlink()

    try:
        source = sqlite3.connect(str(db_path), timeout=30)
        try:
            target = sqlite3.connect(str(tmp))
            try:
                source.backup(target)
                target.commit()
                check = target.execute("PRAGMA integrity_check").fetchone()
                if not check or str(check[0]).lower() != "ok":
                    raise RuntimeError(f"backup integrity check failed: {check}")
            finally:
                target.close()
        finally:
            source.close()
        os.replace(tmp, final)
    except Exception:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise

    prune_backups(out_dir, keep_days)

    if copy_to is not None:
        copy_to = Path(copy_to)
        copy_to.mkdir(parents=True, exist_ok=True)
        target_path = copy_to / final.name
        tmp_copy = target_path.with_name(target_path.name + ".tmp")
        shutil.copy2(final, tmp_copy)
        os.replace(tmp_copy, target_path)
        prune_backups(copy_to, keep_days)

    return final


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Back up the YEDBot SQLite database.")
    parser.add_argument(
        "--db",
        type=Path,
        default=None,
        help="Database file. Default: the app database (server.config.DB_PATH).",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=ROOT / "backups" / "db",
        help="Folder for local backups. Default: backups/db.",
    )
    parser.add_argument(
        "--keep-days",
        type=int,
        default=DEFAULT_KEEP_DAYS,
        help="Delete backups older than this many days. Default: 14.",
    )
    parser.add_argument(
        "--copy-to",
        type=Path,
        default=None,
        help="Also copy the backup to this folder (for example a synced cloud folder).",
    )
    args = parser.parse_args(argv)
    if args.keep_days < 1:
        print("keep-days must be at least 1", file=sys.stderr)
        return 2

    db_path = args.db
    if db_path is None:
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from server.config import DB_PATH

        db_path = DB_PATH

    try:
        path = backup_database(db_path, args.out_dir, args.keep_days, args.copy_to)
    except Exception as exc:  # noqa: BLE001
        print(f"backup failed: {exc}", file=sys.stderr)
        return 1

    print(f"backup ok: {path} ({path.stat().st_size} bytes)")
    if args.copy_to is not None:
        print(f"copied to: {Path(args.copy_to) / path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
