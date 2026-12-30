"""SQLite concurrency tests for M01 (SEC-362).

Each test uses the isolated temporary SQLite file from conftest.py with WAL
mode, busy_timeout and foreign keys enabled. Threads use separate sessions.
"""

from __future__ import annotations

import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import func, select, text

from app.core.exceptions import AppError
from app.core.security import hash_password
from app.models.audit import AuthAuditEvent
from app.models.session import AuthSession
from app.models.user import User
from app.repositories import role_repo, session_repo
from app.services import audit_service, auth_service

PASSWORD = "StrongPass!2026"


def _create_user(db_factory, username: str, role_name: str):
    with db_factory() as session:
        role = role_repo.get_role_by_name(session, role_name)
        user = User(
            username=username,
            email=f"{username}@example.com",
            password_hash=hash_password(PASSWORD),
            status="active",
        )
        session.add(user)
        session.flush()
        role_repo.assign_user_role(session, user.id, role)
        session.commit()
        return user.id


def test_sqlite_pragmas(db):
    if db.get_bind().dialect.name != "sqlite":
        pytest.skip("SQLite PRAGMA test")
    assert db.execute(text("PRAGMA foreign_keys")).scalar() == 1
    assert db.execute(text("PRAGMA busy_timeout")).scalar() == 5000
    assert db.execute(text("PRAGMA journal_mode")).scalar().lower() == "wal"


def test_concurrent_login_requests(db_factory):
    _create_user(db_factory, "concurrentlogin", "operator")

    def do_login(index: int):
        with db_factory() as session:
            return auth_service.login(
                session,
                username="concurrentlogin",
                password=PASSWORD,
                ip_address=f"10.0.0.{index}",
                user_agent="pytest-concurrency",
            )

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(do_login, range(4)))

    assert all(result.access_token for result in results)
    with db_factory() as session:
        user = session.scalars(
            select(User).where(User.username == "concurrentlogin")
        ).first()
        active = session_repo.list_active_for_user(session, user.id)
        assert len(active) == 4
        logins = session.scalars(
            select(func.count(AuthAuditEvent.id)).where(
                AuthAuditEvent.event_type == "login_success"
            )
        ).one()
        assert logins == 4
        assert user.failed_login_attempts == 0


def test_concurrent_failed_logins_lock_account_consistently(db_factory):
    _create_user(db_factory, "concurrentfail", "operator")

    def fail_login(index: int):
        with db_factory() as session:
            try:
                auth_service.login(
                    session,
                    username="concurrentfail",
                    password="WrongPass!2026",
                    ip_address=f"10.0.1.{index}",
                )
            except AppError as exc:
                return exc.status_code, exc.error
        return None

    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(fail_login, range(5)))

    assert all(code in (401, 429) for code, _ in results)
    assert any(code == 429 for code, _ in results)
    with db_factory() as session:
        user = session.scalars(
            select(User).where(User.username == "concurrentfail")
        ).first()
        assert user.failed_login_attempts >= 3
        assert user.locked_until is not None
        locked_events = session.scalars(
            select(func.count(AuthAuditEvent.id)).where(
                AuthAuditEvent.event_type == "login_locked"
            )
        ).one()
        assert locked_events >= 1


def test_concurrent_refresh_same_token_only_one_succeeds(db_factory):
    _create_user(db_factory, "refreshracer", "operator")
    with db_factory() as session:
        tokens = auth_service.login(
            session, username="refreshracer", password=PASSWORD
        )

    def do_refresh(_index: int):
        with db_factory() as session:
            try:
                updated = auth_service.refresh(
                    session, refresh_token=tokens.refresh_token
                )
                return ("ok", updated.refresh_token)
            except AppError as exc:
                return ("error", exc.status_code)

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(do_refresh, range(4)))

    successes = [item for item in results if item[0] == "ok"]
    failures = [item for item in results if item[0] == "error"]
    assert len(successes) == 1
    assert all(status == 401 for _, status in failures)
    with db_factory() as session:
        refreshed_events = session.scalars(
            select(func.count(AuthAuditEvent.id)).where(
                AuthAuditEvent.event_type == "token_refreshed"
            )
        ).one()
        assert refreshed_events == 1
        active_user = session.scalars(
            select(User).where(User.username == "refreshracer")
        ).first()
        assert len(session_repo.list_active_for_user(session, active_user.id)) == 1
    # The old token is no longer usable after the race.
    with db_factory() as session:
        with pytest.raises(AppError) as exc:
            auth_service.refresh(session, refresh_token=tokens.refresh_token)
        assert exc.value.status_code == 401


def test_concurrent_logout_and_session_revocation(db_factory):
    _create_user(db_factory, "logoutracer", "operator")
    tokens = []
    for _ in range(4):
        with db_factory() as session:
            tokens.append(
                auth_service.login(session, username="logoutracer", password=PASSWORD)
            )

    def do_logout(item):
        with db_factory() as session:
            claims = auth_service.decode_access_token(item.access_token)
            auth_session = session_repo.get_by_session_key(session, claims["sid"])
            user = session.scalars(
                select(User).where(User.username == "logoutracer")
            ).first()
            auth_service.logout(session, user=user, auth_session=auth_session)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(do_logout, tokens))

    with db_factory() as session:
        user = session.scalars(
            select(User).where(User.username == "logoutracer")
        ).first()
        assert session_repo.list_active_for_user(session, user.id) == []
        logout_events = session.scalars(
            select(func.count(AuthAuditEvent.id)).where(
                AuthAuditEvent.event_type == "logout"
            )
        ).one()
        assert logout_events == 4


def test_concurrent_session_list_and_login(db_factory):
    _create_user(db_factory, "sessionmix", "operator")
    with db_factory() as session:
        auth_service.login(session, username="sessionmix", password=PASSWORD)

    def worker(index: int):
        if index % 2 == 0:
            with db_factory() as session:
                auth_service.login(session, username="sessionmix", password=PASSWORD)
        else:
            with db_factory() as session:
                user = session.scalars(
                    select(User).where(User.username == "sessionmix")
                ).first()
                session_repo.list_active_for_user(session, user.id)
        return True

    with ThreadPoolExecutor(max_workers=6) as pool:
        assert all(pool.map(worker, range(6)))

    with db_factory() as session:
        user = session.scalars(
            select(User).where(User.username == "sessionmix")
        ).first()
        active = session_repo.list_active_for_user(session, user.id)
        assert 1 <= len(active) <= 4


def test_simultaneous_audit_writes(db_factory):
    def write_event(index: int):
        with db_factory() as session:
            audit_service.record_event(
                session,
                "login_failed",
                username=f"audituser{index}",
                metadata={"index": index},
            )
            session.commit()
        return True

    with ThreadPoolExecutor(max_workers=10) as pool:
        assert all(pool.map(write_event, range(20)))

    with db_factory() as session:
        count = session.scalars(
            select(func.count(AuthAuditEvent.id)).where(
                AuthAuditEvent.event_type == "login_failed"
            )
        ).one()
        assert count == 20


def test_busy_timeout_waits_for_released_lock(db_factory, tmp_path):
    # Find the temporary database path from the session's engine.
    with db_factory() as session:
        bind = session.get_bind()
        if bind.dialect.name != "sqlite":
            pytest.skip("SQLite busy_timeout / file-lock test")
        db_path = bind.url.database
    assert db_path and db_path != ":memory:"

    holder = sqlite3.connect(db_path, timeout=5, check_same_thread=False)
    holder.execute("BEGIN IMMEDIATE")
    holder.execute(
        "INSERT INTO auth_audit_events (event_type, created_at) "
        "VALUES ('login_failed', '2026-01-01 00:00:00')"
    )
    released = threading.Event()

    def release_lock():
        time.sleep(0.4)
        holder.commit()
        holder.close()
        released.set()

    thread = threading.Thread(target=release_lock)
    thread.start()
    started = time.monotonic()
    with db_factory() as session:
        audit_service.record_event(
            session, "login_failed", username="waitingwriter"
        )
        session.commit()
    elapsed = time.monotonic() - started
    thread.join()
    assert released.is_set()
    assert elapsed >= 0.25
    with db_factory() as session:
        count = session.scalars(
            select(func.count(AuthAuditEvent.id)).where(
                AuthAuditEvent.username == "waitingwriter"
            )
        ).one()
        assert count == 1
