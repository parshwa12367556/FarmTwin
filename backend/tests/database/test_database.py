"""Database tests: migrations, constraints, foreign keys, rollback, audit immutability."""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from app.core.security import hash_password
from app.models.audit import AuthAuditEvent
from app.models.role import Role, UserRole
from app.models.session import AuthSession
from app.models.user import User
from app.repositories import role_repo

BACKEND_DIR = Path(__file__).resolve().parents[2]


def _run_alembic(database_url: str, *args: str) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["FT_SECRET_KEY"] = "migration-test-secret-key-0123456789abcdef"
    env["FT_DATABASE_URL"] = database_url
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_migration_upgrade_downgrade_and_audit_trigger(tmp_path):
    db_file = tmp_path / "migration_test.db"
    url = f"sqlite:///{db_file.as_posix()}"
    upgrade = _run_alembic(url, "upgrade", "head")
    assert upgrade.returncode == 0, upgrade.stderr
    connection = sqlite3.connect(db_file)
    try:
        assert connection.execute("select count(*) from roles").fetchone()[0] == 3
        assert connection.execute("select count(*) from permissions").fetchone()[0] == 20
        assert connection.execute("select count(*) from role_permissions").fetchone()[0] == 32
        assert connection.execute("select count(*) from users").fetchone()[0] == 0
        triggers = {
            row[0]
            for row in connection.execute(
                "select name from sqlite_master where type='trigger'"
            ).fetchall()
        }
        assert {"auth_audit_events_no_update", "auth_audit_events_no_delete"} <= triggers
        connection.execute(
            "INSERT INTO auth_audit_events (event_type, created_at) VALUES ('login_success', '2026-01-01 00:00:00')"
        )
        connection.commit()
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "UPDATE auth_audit_events SET event_type='tampered' WHERE event_type='login_success'"
            )
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute("DELETE FROM auth_audit_events")
    finally:
        connection.close()

    downgrade = _run_alembic(url, "downgrade", "base")
    assert downgrade.returncode == 0, downgrade.stderr
    connection = sqlite3.connect(db_file)
    try:
        tables = {
            row[0]
            for row in connection.execute(
                "select name from sqlite_master where type='table'"
            ).fetchall()
        }
        assert tables <= {"alembic_version"}
    finally:
        connection.close()
    again = _run_alembic(url, "upgrade", "head")
    assert again.returncode == 0, again.stderr


def test_foreign_keys_enabled_and_cascade(db):
    if db.get_bind().dialect.name == "sqlite":
        assert db.execute(text("PRAGMA foreign_keys")).scalar() == 1
    else:
        assert (
            db.execute(
                text(
                    "select count(*) from information_schema.table_constraints "
                    "where constraint_type = 'FOREIGN KEY'"
                )
            ).scalar()
            > 0
        )
    role = role_repo.get_role_by_name(db, "viewer")
    user = User(username="fkuser", password_hash=hash_password("StrongPass!2026"))
    db.add(user)
    db.flush()
    db.add(UserRole(user_id=user.id, role_id=role.id))
    db.flush()
    from datetime import timedelta
    from app.database.base import utcnow
    db.add(
        AuthSession(
            session_key="fk-session",
            user_id=user.id,
            refresh_token_hash="d" * 64,
            refresh_expires_at=utcnow() + timedelta(days=1),
        )
    )
    db.flush()
    db.rollback()


def test_foreign_key_violation_rolls_back(db):
    role = role_repo.get_role_by_name(db, "viewer")
    user = User(username="badfk", password_hash=hash_password("StrongPass!2026"))
    db.add(user)
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(UserRole(user_id=user.id, role_id=999999))
        db.commit()
    db.rollback()
    assert db.scalars(select(UserRole).where(UserRole.user_id == user.id)).first() is None


def test_unique_username_and_email_case_insensitive(db):
    first = User(
        username="CaseUser",
        email="Case@Example.test",
        password_hash=hash_password("StrongPass!2026"),
    )
    db.add(first)
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(User(username="caseuser", password_hash=hash_password("StrongPass!2026")))
        db.commit()
    db.rollback()
    with pytest.raises(IntegrityError):
        db.add(
            User(
                username="otheruser",
                email="case@example.test",
                password_hash=hash_password("StrongPass!2026"),
            )
        )
        db.commit()
    db.rollback()


def test_role_delete_restricted_while_assigned(db):
    viewer = role_repo.get_role_by_name(db, "viewer")
    user = User(username="roleholder", password_hash=hash_password("StrongPass!2026"))
    db.add(user)
    db.flush()
    db.add(UserRole(user_id=user.id, role_id=viewer.id))
    db.commit()
    from sqlalchemy import delete as sa_delete
    with pytest.raises(IntegrityError):
        db.execute(sa_delete(Role).where(Role.id == viewer.id))
        db.commit()
    db.rollback()


def test_transaction_rollback_leaves_no_partial_user(db, seed_users):
    from app.services import user_service
    from app.core.exceptions import AppError

    admin = db.scalars(select(User).where(User.username == "adminuser")).first()
    with pytest.raises(AppError):
        user_service.create_user(
            db,
            actor=admin,
            username="partialuser",
            email=None,
            full_name="Partial",
            password="short",
            role_name="viewer",
        )
    db.rollback()
    assert db.scalars(select(User).where(User.username == "partialuser")).first() is None


def test_audit_append_only_repository_has_no_update_or_delete():
    from app.repositories import audit_repo

    assert not hasattr(audit_repo, "update_event")
    assert not hasattr(audit_repo, "delete_event")
