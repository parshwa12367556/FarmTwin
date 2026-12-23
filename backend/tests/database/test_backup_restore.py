"""Backup and restore tests on temporary SQLite databases (SEC-358, DBR-07/10)."""

from __future__ import annotations

import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from app.database.session import make_engine
from app.models.audit import AuthAuditEvent
from app.models.user import User
from app.services import auth_service, bootstrap_service, user_service

BACKEND_DIR = Path(__file__).resolve().parents[2]
ADMIN_PASSWORD = "FieldRover!2026"


def _run_alembic(database_url: str, *args: str) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["FT_SECRET_KEY"] = "backup-restore-secret-key-0123456789abcdef0123456789"
    env["FT_DATABASE_URL"] = database_url
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


def _source_data(source: sqlite3.Connection) -> dict:
    return {
        "users": source.execute(
            "SELECT id, username, status FROM users ORDER BY id"
        ).fetchall(),
        "roles": source.execute("SELECT name FROM roles ORDER BY id").fetchall(),
        "permissions": source.execute(
            "SELECT name FROM permissions ORDER BY id"
        ).fetchall(),
        "user_roles": source.execute(
            "SELECT user_id, role_id FROM user_roles ORDER BY user_id"
        ).fetchall(),
        "role_permissions": source.execute(
            "SELECT role_id, permission_id FROM role_permissions ORDER BY role_id, permission_id"
        ).fetchall(),
        "audit_events": source.execute(
            "SELECT id, event_type FROM auth_audit_events ORDER BY id"
        ).fetchall(),
        "sessions": source.execute(
            "SELECT session_key, user_id, revoked_at FROM auth_sessions ORDER BY id"
        ).fetchall(),
        "alembic": source.execute(
            "SELECT version_num FROM alembic_version ORDER BY version_num"
        ).fetchall(),
    }


def test_backup_restore_consistency_and_migration_compatibility(tmp_path):
    source_path = tmp_path / "source" / "FarmTwin.db"
    source_path.parent.mkdir(parents=True)
    source_url = f"sqlite:///{source_path.as_posix()}"
    assert _run_alembic(source_url, "upgrade", "head").returncode == 0

    engine = make_engine(source_url)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with SessionLocal() as session:
        admin = bootstrap_service.create_initial_admin(
            session,
            username="backupadmin",
            password=ADMIN_PASSWORD,
            email="backupadmin@example.com",
            full_name="Backup Admin",
        )
        user_service.create_user(
            session,
            actor=admin,
            username="backupoperator",
            email=None,
            full_name="Backup Operator",
            password="RoverField!2027",
            role_name="operator",
        )
        tokens = auth_service.login(
            session, username="backupadmin", password=ADMIN_PASSWORD
        )
        assert tokens.access_token
    engine.dispose()

    backup_dir = tmp_path / "backups"
    backup_dir.mkdir()
    backup_path = backup_dir / "FarmTwin_m01_backup.db"
    source_conn = sqlite3.connect(source_path)
    backup_conn = sqlite3.connect(backup_path)
    try:
        source_conn.backup(backup_conn)
        backup_conn.commit()
        assert backup_conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert backup_conn.execute("PRAGMA foreign_key_check").fetchall() == []
        source_data = _source_data(source_conn)
    finally:
        backup_conn.close()
        source_conn.close()

    # Sensitive values must not appear as plain text in the backup file.
    raw = backup_path.read_bytes()
    assert ADMIN_PASSWORD.encode() not in raw
    assert b"RoverField!2027" not in raw
    assert b"$argon2id$" in raw

    # Restore into a separate temporary location.
    restore_dir = tmp_path / "restore"
    restore_dir.mkdir()
    restored_path = restore_dir / "FarmTwin_restored.db"
    shutil.copy2(backup_path, restored_path)
    restored_conn = sqlite3.connect(restored_path)
    try:
        assert restored_conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert restored_conn.execute("PRAGMA foreign_key_check").fetchall() == []
        restored_data = _source_data(restored_conn)
        assert restored_data == source_data
        assert [row[1] for row in restored_data["users"]] == [
            "backupadmin",
            "backupoperator",
        ]
        assert {row[0] for row in restored_data["roles"]} == {
            "administrator",
            "operator",
            "viewer",
        }
        assert len(restored_data["permissions"]) == 19
        event_types = {row[1] for row in restored_data["audit_events"]}
        assert {"account_created", "login_success"} <= event_types
        # Roles and permissions for the restored users are intact.
        assert len(restored_data["user_roles"]) == 2
    finally:
        restored_conn.close()

    # Migration compatibility after restore: upgrade is a clean no-op.
    restored_url = f"sqlite:///{restored_path.as_posix()}"
    upgrade = _run_alembic(restored_url, "upgrade", "head")
    assert upgrade.returncode == 0, upgrade.stderr
    current = _run_alembic(restored_url, "current")
    assert current.returncode == 0, current.stderr
    # Head now includes the M02 migration after the M01 initial schema.
    assert "b8e4f1c2a9d7" in current.stdout

    # The restored database still works for login and queries.
    restored_engine = make_engine(restored_url)
    RestoredSession = sessionmaker(bind=restored_engine)
    with RestoredSession() as session:
        user = session.scalars(select(User).where(User.username == "backupadmin")).first()
        assert user is not None
        assert session.scalar(select(func.count(AuthAuditEvent.id))) >= 3
        restored_tokens = auth_service.login(
            session, username="backupadmin", password=ADMIN_PASSWORD
        )
        assert restored_tokens.access_token
    restored_engine.dispose()

    # Backup handles are outside web-served folders and ignored by git.
    gitignore = (BACKEND_DIR.parent / ".gitignore").read_text(encoding="utf-8")
    assert "*.db" in gitignore and "backups/" in gitignore
    assert backup_path.is_file() and backup_path.parent == backup_dir
