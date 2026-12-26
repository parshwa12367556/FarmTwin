"""Tests for the FarmTwin SQLite backup/restore service and CLI."""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import pytest

from app.services import backup_service

BACKEND_DIR = Path(__file__).resolve().parents[2]


def _make_migrated_db(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["FT_SECRET_KEY"] = "backup-svc-test-secret-0123456789abcdef"
    env["FT_DATABASE_URL"] = f"sqlite:///{db_path.as_posix()}"
    proc = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr


def test_backup_verify_restore_and_audit_record(tmp_path):
    src = tmp_path / "data" / "FarmTwin.db"
    bkp_dir = tmp_path / "backups"
    _make_migrated_db(src)

    # Enable WAL and insert a user row while simulating live data.
    conn = sqlite3.connect(src)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute(
        "INSERT INTO users (username, email, password_hash, status, failed_login_attempts, password_changed_at, created_at, updated_at) "
        "VALUES ('farmer1', 'f1@example.test', '$argon2id$dummy', 'active', 0, '2026-12-26T00:00:00+00:00', '2026-12-26T00:00:00+00:00', '2026-12-26T00:00:00+00:00')"
    )
    conn.commit()
    conn.close()

    bkp_path, manifest_path, manifest = backup_service.create_backup(
        src, bkp_dir, backup_type="manual", notes="test snapshot"
    )
    assert bkp_path.is_file()
    assert manifest_path.is_file()
    assert manifest.alembic_revision == "a8b4c2d9e1f3"
    assert manifest.table_counts["users"] == 1
    assert len(manifest.table_counts) == 57

    # Backup metadata recorded in source DB backup_records table.
    src_conn = sqlite3.connect(src)
    rec = src_conn.execute(
        "SELECT backup_uid, status, backup_type FROM backup_records WHERE backup_uid = ?",
        (manifest.backup_uid,),
    ).fetchone()
    src_conn.close()
    assert rec == (manifest.backup_uid, "verified", "manual")

    # Verify passes cleanly.
    ver = backup_service.verify_backup(bkp_path)
    assert ver.ok is True
    assert ver.sha256_match is True
    assert ver.integrity_check == "ok"
    assert ver.foreign_key_violations == 0
    assert ver.table_count_mismatches == {}

    # Restore to a brand-new target path succeeds.
    restore_target = tmp_path / "restore" / "FarmTwin_restored.db"
    post, safety = backup_service.restore_backup(bkp_path, restore_target)
    assert post.ok is True
    assert safety is None

    # Refuses overwrite without overwrite=True.
    with pytest.raises(backup_service.BackupError, match="already exists"):
        backup_service.restore_backup(bkp_path, restore_target)

    # Refuses overwrite without backup_existing_dir.
    with pytest.raises(backup_service.BackupError, match="backup_existing_dir"):
        backup_service.restore_backup(bkp_path, restore_target, overwrite=True)

    # Overwrite with safety backup creates pre_restore snapshot and removes stale sidecars.
    stale_wal = Path(f"{restore_target}-wal")
    stale_wal.write_bytes(b"stale")
    post2, safety2 = backup_service.restore_backup(
        bkp_path, restore_target, overwrite=True, backup_existing_dir=bkp_dir
    )
    assert post2.ok is True
    assert safety2 is not None and safety2.is_file()
    assert "pre_restore" in safety2.name
    assert not stale_wal.exists()


def test_verify_detects_tampering_and_rejects_web_root(tmp_path):
    src = tmp_path / "data" / "FarmTwin.db"
    _make_migrated_db(src)

    # Refuse backups inside frontend/ or public/.
    with pytest.raises(backup_service.BackupError, match="web-served"):
        backup_service.create_backup(src, tmp_path / "frontend" / "backups")

    bkp_dir = tmp_path / "backups"
    bkp_path, manifest_path, _m = backup_service.create_backup(src, bkp_dir, record_in_source_db=False)

    # Tamper with manifest row count -> verify fails.
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    data["table_counts"]["users"] = 999
    manifest_path.write_text(json.dumps(data), encoding="utf-8")
    ver_count = backup_service.verify_backup(bkp_path)
    assert ver_count.ok is False
    assert "users" in ver_count.table_count_mismatches

    # Tamper with file bytes -> SHA-256 mismatch & restore refuses.
    bkp_path.write_bytes(b"corrupted-data")
    ver_bad = backup_service.verify_backup(bkp_path)
    assert ver_bad.ok is False
    assert ver_bad.sha256_match is False
    with pytest.raises(backup_service.BackupError, match="invalid backup"):
        backup_service.restore_backup(bkp_path, tmp_path / "out.db")


def test_prune_dry_run_and_keep_last(tmp_path):
    src = tmp_path / "data" / "FarmTwin.db"
    bkp_dir = tmp_path / "backups"
    _make_migrated_db(src)

    created = []
    for i in range(3):
        p, _mp, _m = backup_service.create_backup(src, bkp_dir, record_in_source_db=False)
        created.append(p)
        os.utime(p, (time.time() + i * 10, time.time() + i * 10))

    with pytest.raises(backup_service.BackupError, match="at least 1"):
        backup_service.prune_backups(bkp_dir, keep_last=0)

    dry = backup_service.prune_backups(bkp_dir, keep_last=1, dry_run=True)
    assert len(dry["kept"]) == 1
    assert len(dry["candidates"]) == 2
    assert dry["deleted"] == []
    assert all(p.exists() for p in created)

    real = backup_service.prune_backups(bkp_dir, keep_last=1, dry_run=False)
    assert len(real["deleted"]) == 2
    assert created[-1].exists()
    assert not created[0].exists()


def test_backup_restore_cli_smoke(tmp_path):
    src = tmp_path / "data" / "FarmTwin.db"
    bkp_dir = tmp_path / "backups"
    _make_migrated_db(src)

    script = BACKEND_DIR / "scripts" / "backup_restore.py"
    r_bkp = subprocess.run(
        [sys.executable, str(script), "backup", "--db", str(src), "--dir", str(bkp_dir)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert r_bkp.returncode == 0, r_bkp.stderr
    bkp_info = json.loads(r_bkp.stdout)

    r_ver = subprocess.run(
        [sys.executable, str(script), "verify", bkp_info["backup_path"]],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert r_ver.returncode == 0, r_ver.stderr
    assert json.loads(r_ver.stdout)["ok"] is True

    r_list = subprocess.run(
        [sys.executable, str(script), "list", "--dir", str(bkp_dir)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert r_list.returncode == 0, r_list.stderr
    assert len(json.loads(r_list.stdout)) == 1
