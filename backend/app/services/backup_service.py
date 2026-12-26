"""SQLite online backup, verification, restore, and retention service.

Implements ADR-001 (DBR-07, DBR-10), SEC-358, and SEC-BKP (BK-01..BK-08):
- Uses SQLite's online backup API (safe under WAL mode).
- Writes UTC-timestamped files outside web-served directories.
- Emits a companion SHA-256 + row-count JSON manifest.
- Verifies checksum, ``PRAGMA integrity_check``, ``PRAGMA foreign_key_check``,
  Alembic revision, and row counts.
- Never overwrites an existing database without explicit confirmation and a
  verified ``pre_restore`` safety backup.
- Dry-run pruning by default; always retains at least ``keep_last >= 1`` copies.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import shutil
import sqlite3
import tempfile
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger("farmtwin.backup")

VALID_BACKUP_TYPES = ("manual", "pre_migration", "scheduled", "pre_restore")
_SAFE_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_HASH_CHUNK_BYTES = 1024 * 1024
_SQLITE_SIDECARS = ("-wal", "-shm", "-journal")


class BackupError(RuntimeError):
    """Raised when a backup, verification, or restore safety check fails."""


@dataclass(frozen=True)
class BackupManifest:
    backup_uid: str
    filename: str
    backup_type: str
    created_at_utc: str
    size_bytes: int
    sha256: str
    alembic_revision: str | None
    integrity_check: str
    foreign_key_check_ok: bool
    table_counts: dict[str, int]
    notes: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class VerificationResult:
    ok: bool
    backup_path: str
    sha256: str
    sha256_match: bool | None
    integrity_check: str
    foreign_key_violations: int
    alembic_revision: str | None
    table_count_mismatches: dict[str, dict[str, int | None]]
    errors: list[str]


def _quote_ident(name: str) -> str:
    if not _SAFE_IDENT_RE.match(name):
        raise BackupError(f"Unsafe SQLite identifier encountered: {name!r}")
    return f'"{name}"'


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(_HASH_CHUNK_BYTES):
            digest.update(chunk)
    return digest.hexdigest()


def _restrict_dir_permissions(path: Path) -> None:
    if os.name == "posix":
        os.chmod(path, 0o700)


def _restrict_file_permissions(path: Path) -> None:
    if os.name == "posix":
        os.chmod(path, 0o600)


def _ensure_safe_backup_dir(backup_dir: Path) -> Path:
    resolved = backup_dir.resolve()
    parts_lower = {p.lower() for p in resolved.parts}
    if "frontend" in parts_lower or "public" in parts_lower or "static" in parts_lower:
        raise BackupError("Backup directory must not be inside a web-served folder")
    resolved.mkdir(parents=True, exist_ok=True)
    _restrict_dir_permissions(resolved)
    return resolved


def _manifest_path_for(backup_path: Path) -> Path:
    return backup_path.with_name(f"{backup_path.name}.manifest.json")


def _inspect_sqlite(path: Path) -> tuple[str, int, str | None, dict[str, int]]:
    conn = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True, timeout=30)
    try:
        integrity = str(conn.execute("PRAGMA integrity_check").fetchone()[0])
        fk_rows = conn.execute("PRAGMA foreign_key_check").fetchall()
        tables = sorted(
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
        )
        counts: dict[str, int] = {}
        for table in tables:
            quoted = _quote_ident(table)
            counts[table] = int(conn.execute(f"SELECT COUNT(*) FROM {quoted}").fetchone()[0])  # nosec B608
        alembic_rev: str | None = None
        if "alembic_version" in counts:
            row = conn.execute("SELECT version_num FROM alembic_version LIMIT 1").fetchone()
            alembic_rev = str(row[0]) if row else None
        return integrity, len(fk_rows), alembic_rev, counts
    finally:
        conn.close()


def _record_backup_in_db(db_path: Path, manifest: BackupManifest, file_path: Path, status: str) -> None:
    """Best-effort insert into ``backup_records`` when the table exists."""
    conn = sqlite3.connect(db_path, timeout=30)
    try:
        has_table = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='backup_records'"
        ).fetchone()
        if not has_table:
            return
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute(
            """
            INSERT INTO backup_records (
                backup_uid, filename, file_path, size_bytes, sha256,
                alembic_revision, integrity_check_result, foreign_key_check_ok,
                backup_type, status, table_counts_json, notes, created_at, verified_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                manifest.backup_uid,
                manifest.filename,
                str(file_path),
                manifest.size_bytes,
                manifest.sha256,
                manifest.alembic_revision,
                manifest.integrity_check,
                1 if manifest.foreign_key_check_ok else 0,
                manifest.backup_type,
                status,
                json.dumps(manifest.table_counts, sort_keys=True),
                manifest.notes[:300] if manifest.notes else None,
                manifest.created_at_utc,
                manifest.created_at_utc if status == "verified" else None,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def _remove_sidecars(db_path: Path) -> None:
    for suffix in _SQLITE_SIDECARS:
        sidecar = Path(f"{db_path}{suffix}")
        if sidecar.exists():
            sidecar.unlink()


def create_backup(
    source_db: Path,
    backup_dir: Path,
    *,
    backup_type: str = "manual",
    notes: str | None = None,
    record_in_source_db: bool = True,
) -> tuple[Path, Path, BackupManifest]:
    """Create a WAL-safe verified SQLite backup with a SHA-256 manifest."""
    if backup_type not in VALID_BACKUP_TYPES:
        raise BackupError(f"Invalid backup_type: {backup_type!r}")
    src = source_db.resolve()
    if not src.is_file():
        raise BackupError(f"Source database does not exist: {src}")
    dest_dir = _ensure_safe_backup_dir(backup_dir)

    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    uid = f"bkp-{stamp}-{uuid.uuid4().hex[:8]}"
    filename = f"FarmTwin_{stamp}_{backup_type}_{uid[-8:]}.db"
    dest = dest_dir / filename
    tmp_dest = dest_dir / f".{filename}.tmp"

    src_conn = sqlite3.connect(f"file:{src.as_posix()}?mode=ro", uri=True, timeout=30)
    dst_conn = sqlite3.connect(tmp_dest, timeout=30)
    try:
        src_conn.backup(dst_conn)
        dst_conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        dst_conn.execute("PRAGMA journal_mode=DELETE")
        dst_conn.commit()
    except Exception:
        dst_conn.close()
        src_conn.close()
        if tmp_dest.exists():
            tmp_dest.unlink()
        raise
    finally:
        dst_conn.close()
        src_conn.close()

    _remove_sidecars(tmp_dest)
    integrity, fk_violations, alembic_rev, counts = _inspect_sqlite(tmp_dest)
    if integrity != "ok" or fk_violations != 0:
        tmp_dest.unlink(missing_ok=True)
        raise BackupError(
            f"Backup verification failed (integrity={integrity!r}, fk_violations={fk_violations})"
        )

    os.replace(tmp_dest, dest)
    _restrict_file_permissions(dest)
    sha256 = _sha256_file(dest)
    size_bytes = dest.stat().st_size

    manifest = BackupManifest(
        backup_uid=uid,
        filename=filename,
        backup_type=backup_type,
        created_at_utc=now.isoformat(),
        size_bytes=size_bytes,
        sha256=sha256,
        alembic_revision=alembic_rev,
        integrity_check=integrity,
        foreign_key_check_ok=True,
        table_counts=counts,
        notes=notes,
    )
    manifest_path = _manifest_path_for(dest)
    manifest_path.write_text(json.dumps(manifest.to_dict(), indent=2, sort_keys=True), encoding="utf-8")
    _restrict_file_permissions(manifest_path)

    if record_in_source_db:
        try:
            _record_backup_in_db(src, manifest, dest, status="verified")
        except sqlite3.Error as exc:
            logger.warning("Could not record backup metadata in source DB: %s", exc)

    return dest, manifest_path, manifest


def verify_backup(
    backup_path: Path,
    *,
    manifest_path: Path | None = None,
) -> VerificationResult:
    """Verify backup integrity, foreign keys, SHA-256, and manifest row counts."""
    bkp = backup_path.resolve()
    if not bkp.is_file():
        return VerificationResult(
            ok=False,
            backup_path=str(bkp),
            sha256="",
            sha256_match=None,
            integrity_check="missing",
            foreign_key_violations=-1,
            alembic_revision=None,
            table_count_mismatches={},
            errors=["Backup file does not exist"],
        )

    errors: list[str] = []
    sha256 = _sha256_file(bkp)
    m_path = manifest_path.resolve() if manifest_path else _manifest_path_for(bkp)
    sha256_match: bool | None = None
    expected_counts: dict[str, int] | None = None
    expected_rev: str | None = None

    if m_path.is_file():
        try:
            data = json.loads(m_path.read_text(encoding="utf-8"))
            sha256_match = data.get("sha256") == sha256
            if not sha256_match:
                errors.append("SHA-256 checksum does not match manifest")
            expected_counts = data.get("table_counts")
            expected_rev = data.get("alembic_revision")
        except (OSError, ValueError) as exc:
            errors.append(f"Manifest could not be parsed: {exc}")

    try:
        integrity, fk_violations, alembic_rev, actual_counts = _inspect_sqlite(bkp)
    except sqlite3.DatabaseError as exc:
        return VerificationResult(
            ok=False,
            backup_path=str(bkp),
            sha256=sha256,
            sha256_match=sha256_match,
            integrity_check="corrupt",
            foreign_key_violations=-1,
            alembic_revision=None,
            table_count_mismatches={},
            errors=[*errors, f"SQLite error: {exc}"],
        )

    if integrity != "ok":
        errors.append(f"PRAGMA integrity_check returned {integrity!r}")
    if fk_violations != 0:
        errors.append(f"PRAGMA foreign_key_check found {fk_violations} violation(s)")

    mismatches: dict[str, dict[str, int | None]] = {}
    if expected_counts is not None:
        all_tables = sorted(set(expected_counts) | set(actual_counts))
        for table in all_tables:
            exp = expected_counts.get(table)
            act = actual_counts.get(table)
            if exp != act:
                mismatches[table] = {"expected": exp, "actual": act}
        if mismatches:
            errors.append(f"Row count mismatch in tables: {', '.join(sorted(mismatches))}")
    if expected_rev is not None and alembic_rev != expected_rev:
        errors.append(f"Alembic revision mismatch: expected {expected_rev!r}, got {alembic_rev!r}")

    return VerificationResult(
        ok=len(errors) == 0,
        backup_path=str(bkp),
        sha256=sha256,
        sha256_match=sha256_match,
        integrity_check=integrity,
        foreign_key_violations=fk_violations,
        alembic_revision=alembic_rev,
        table_count_mismatches=mismatches,
        errors=errors,
    )


def restore_backup(
    backup_path: Path,
    target_path: Path,
    *,
    overwrite: bool = False,
    backup_existing_dir: Path | None = None,
    manifest_path: Path | None = None,
) -> tuple[VerificationResult, Path | None]:
    """Restore a verified backup to ``target_path`` safely and atomically."""
    verification = verify_backup(backup_path, manifest_path=manifest_path)
    if not verification.ok:
        raise BackupError(
            f"Refusing to restore invalid backup: {'; '.join(verification.errors)}"
        )

    target = target_path.resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    safety_backup: Path | None = None

    if target.exists():
        if not overwrite:
            raise BackupError(
                f"Target database already exists ({target}). Pass overwrite=True after confirmation."
            )
        if backup_existing_dir is None:
            raise BackupError(
                "backup_existing_dir is required when overwriting an existing database"
            )
        safety_backup, _mp, _m = create_backup(
            target,
            backup_existing_dir,
            backup_type="pre_restore",
            notes=f"Safety snapshot before restoring {backup_path.name}",
            record_in_source_db=False,
        )

    # Copy the already-verified self-contained backup byte-for-byte into a temp
    # file in the target directory, fsync, remove stale sidecars, then atomically replace.
    fd, tmp_name = tempfile.mkstemp(prefix=".restore_", suffix=".db", dir=str(target.parent))
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        shutil.copy2(backup_path.resolve(), tmp_path)
        with tmp_path.open("rb+") as handle:
            handle.flush()
            os.fsync(handle.fileno())
        _remove_sidecars(tmp_path)
        _remove_sidecars(target)
        os.replace(tmp_path, target)
        _restrict_file_permissions(target)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise

    post_check = verify_backup(
        target,
        manifest_path=manifest_path if manifest_path else _manifest_path_for(backup_path.resolve()),
    )
    if not post_check.ok:
        raise BackupError(
            f"Post-restore verification failed: {'; '.join(post_check.errors)}"
        )
    return post_check, safety_backup


def list_backups(backup_dir: Path) -> list[dict[str, Any]]:
    """List SQLite backups in ``backup_dir`` newest-first with manifest metadata."""
    resolved = backup_dir.resolve()
    if not resolved.exists():
        return []
    items: list[dict[str, Any]] = []
    for path in sorted(resolved.glob("FarmTwin_*.db"), key=lambda p: p.stat().st_mtime, reverse=True):
        m_path = _manifest_path_for(path)
        manifest_data: dict[str, Any] | None = None
        if m_path.is_file():
            try:
                manifest_data = json.loads(m_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                manifest_data = None
        items.append(
            {
                "filename": path.name,
                "path": str(path),
                "size_bytes": path.stat().st_size,
                "has_manifest": manifest_data is not None,
                "backup_type": manifest_data.get("backup_type") if manifest_data else None,
                "created_at_utc": manifest_data.get("created_at_utc") if manifest_data else None,
                "alembic_revision": manifest_data.get("alembic_revision") if manifest_data else None,
                "sha256": manifest_data.get("sha256") if manifest_data else None,
            }
        )
    return items


def prune_backups(
    backup_dir: Path,
    *,
    keep_last: int = 10,
    dry_run: bool = True,
) -> dict[str, list[str]]:
    """Identify (and delete when ``dry_run=False``) backups older than ``keep_last``."""
    if keep_last < 1:
        raise BackupError("keep_last must be at least 1")
    resolved = backup_dir.resolve()
    if not resolved.exists():
        return {"kept": [], "candidates": [], "deleted": []}
    files = sorted(
        resolved.glob("FarmTwin_*.db"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    kept = files[:keep_last]
    candidates = files[keep_last:]
    deleted: list[str] = []
    if not dry_run:
        for path in candidates:
            m_path = _manifest_path_for(path)
            path.unlink(missing_ok=True)
            m_path.unlink(missing_ok=True)
            deleted.append(str(path))
    return {
        "kept": [str(p) for p in kept],
        "candidates": [str(p) for p in candidates],
        "deleted": deleted,
    }
