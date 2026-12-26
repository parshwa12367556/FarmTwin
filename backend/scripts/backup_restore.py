"""CLI for FarmTwin SQLite backup, verification, restore, pruning, and safe migrations.

Usage examples (run from ``backend/``):
  python scripts/backup_restore.py backup --db FarmTwin.db --dir backups --type manual
  python scripts/backup_restore.py verify backups/FarmTwin_20261226T023000Z_manual_abcd1234.db
  python scripts/backup_restore.py restore backups/<file>.db --target restore_test/FarmTwin.db
  python scripts/backup_restore.py list --dir backups
  python scripts/backup_restore.py prune --dir backups --keep-last 10
  python scripts/backup_restore.py migrate-safe --db FarmTwin.db --dir backups
"""

from __future__ import annotations

import argparse
import json
import os
import re
# Used only to invoke alembic upgrade without shell=True.
import subprocess  # nosec B404
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services import backup_service  # noqa: E402


def _cmd_backup(args: argparse.Namespace) -> int:
    bkp, manifest_path, manifest = backup_service.create_backup(
        Path(args.db),
        Path(args.dir),
        backup_type=args.type,
        notes=args.notes,
        record_in_source_db=not args.no_db_record,
    )
    print(
        json.dumps(
            {
                "status": "ok",
                "backup_path": str(bkp),
                "manifest_path": str(manifest_path),
                "backup_uid": manifest.backup_uid,
                "alembic_revision": manifest.alembic_revision,
                "sha256": manifest.sha256,
                "size_bytes": manifest.size_bytes,
                "tables": len(manifest.table_counts),
            },
            indent=2,
        )
    )
    return 0


def _cmd_verify(args: argparse.Namespace) -> int:
    res = backup_service.verify_backup(
        Path(args.backup_file),
        manifest_path=Path(args.manifest) if args.manifest else None,
    )
    print(json.dumps(res.__dict__, indent=2))
    return 0 if res.ok else 1


def _cmd_restore(args: argparse.Namespace) -> int:
    post, safety = backup_service.restore_backup(
        Path(args.backup_file),
        Path(args.target),
        overwrite=args.overwrite,
        backup_existing_dir=Path(args.backup_existing_dir) if args.backup_existing_dir else None,
        manifest_path=Path(args.manifest) if args.manifest else None,
    )
    print(
        json.dumps(
            {
                "status": "ok",
                "target": str(Path(args.target).resolve()),
                "safety_backup": str(safety) if safety else None,
                "alembic_revision": post.alembic_revision,
                "integrity_check": post.integrity_check,
                "foreign_key_violations": post.foreign_key_violations,
            },
            indent=2,
        )
    )
    return 0


def _cmd_list(args: argparse.Namespace) -> int:
    print(json.dumps(backup_service.list_backups(Path(args.dir)), indent=2))
    return 0


def _cmd_prune(args: argparse.Namespace) -> int:
    result = backup_service.prune_backups(
        Path(args.dir), keep_last=args.keep_last, dry_run=not args.confirm
    )
    result["dry_run"] = not args.confirm
    print(json.dumps(result, indent=2))
    return 0


def _cmd_migrate_safe(args: argparse.Namespace) -> int:
    if not re.match(r"^(head|base|[0-9a-f]{12})$", args.target):
        raise backup_service.BackupError(
            f"Invalid Alembic target revision: {args.target!r}"
        )
    db_path = Path(args.db).resolve()
    backup_dir = Path(args.dir).resolve()
    bkp, _mp, manifest = backup_service.create_backup(
        db_path,
        backup_dir,
        backup_type="pre_migration",
        notes=f"Pre-migration snapshot before alembic upgrade {args.target}",
        record_in_source_db=False,
    )
    env = os.environ.copy()
    env["FT_DATABASE_URL"] = f"sqlite:///{db_path.as_posix()}"
    env.setdefault("FT_SECRET_KEY", "migration-cli-placeholder-secret-0123456789abcdef")
    proc = subprocess.run(  # nosec B603
        [sys.executable, "-m", "alembic", "upgrade", args.target],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    if proc.returncode != 0:
        print(
            json.dumps(
                {
                    "status": "migration_failed",
                    "safety_backup": str(bkp),
                    "previous_revision": manifest.alembic_revision,
                    "stderr": proc.stderr.strip(),
                },
                indent=2,
            )
        )
        return proc.returncode
    post = backup_service.verify_backup(db_path, manifest_path=Path("__none__"))
    print(
        json.dumps(
            {
                "status": "ok" if post.ok else "post_check_failed",
                "safety_backup": str(bkp),
                "previous_revision": manifest.alembic_revision,
                "new_revision": post.alembic_revision,
                "integrity_check": post.integrity_check,
                "foreign_key_violations": post.foreign_key_violations,
            },
            indent=2,
        )
    )
    return 0 if post.ok else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="FarmTwin SQLite Backup & Restore CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_bkp = sub.add_parser("backup", help="Create a verified WAL-safe SQLite backup")
    p_bkp.add_argument("--db", default="FarmTwin.db")
    p_bkp.add_argument("--dir", default="backups")
    p_bkp.add_argument("--type", choices=backup_service.VALID_BACKUP_TYPES, default="manual")
    p_bkp.add_argument("--notes", default=None)
    p_bkp.add_argument("--no-db-record", action="store_true")
    p_bkp.set_defaults(func=_cmd_backup)

    p_ver = sub.add_parser("verify", help="Verify backup integrity, FKs, checksum, and manifest")
    p_ver.add_argument("backup_file")
    p_ver.add_argument("--manifest", default=None)
    p_ver.set_defaults(func=_cmd_verify)

    p_res = sub.add_parser("restore", help="Safely restore a verified backup to a target DB path")
    p_res.add_argument("backup_file")
    p_res.add_argument("--target", required=True)
    p_res.add_argument("--overwrite", action="store_true")
    p_res.add_argument("--backup-existing-dir", default=None)
    p_res.add_argument("--manifest", default=None)
    p_res.set_defaults(func=_cmd_restore)

    p_list = sub.add_parser("list", help="List backups with manifest metadata")
    p_list.add_argument("--dir", default="backups")
    p_list.set_defaults(func=_cmd_list)

    p_prune = sub.add_parser("prune", help="Prune old backups (dry-run unless --confirm)")
    p_prune.add_argument("--dir", default="backups")
    p_prune.add_argument("--keep-last", type=int, default=10)
    p_prune.add_argument("--confirm", action="store_true")
    p_prune.set_defaults(func=_cmd_prune)

    p_mig = sub.add_parser("migrate-safe", help="Back up DB, run Alembic upgrade, and verify")
    p_mig.add_argument("--db", default="FarmTwin.db")
    p_mig.add_argument("--dir", default="backups")
    p_mig.add_argument("--target", default="head")
    p_mig.set_defaults(func=_cmd_migrate_safe)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return args.func(args)
    except backup_service.BackupError as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, indent=2), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
