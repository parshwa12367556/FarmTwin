"""Unit tests: permission evaluation, role assignment, session expiry."""

from __future__ import annotations

from datetime import timedelta

from app.core.exceptions import AppError
from app.database.base import utcnow
from app.models.session import AuthSession
from app.permissions.definitions import (
    APPROVED_ROLE_NAMES,
    ROLE_PERMISSIONS,
    ROLE_DEFINITIONS,
)
from app.repositories import role_repo, session_repo


def test_three_approved_roles_only():
    assert set(APPROVED_ROLE_NAMES) == {"administrator", "operator", "viewer"}
    assert set(ROLE_DEFINITIONS.keys()) == set(APPROVED_ROLE_NAMES)


def test_operator_and_viewer_permission_evaluation():
    admin = set(ROLE_PERMISSIONS["administrator"])
    operator = set(ROLE_PERMISSIONS["operator"])
    viewer = set(ROLE_PERMISSIONS["viewer"])
    assert {"users:create", "roles:manage_permissions", "settings:manage"} <= admin
    assert {"movement:control", "pump:control", "alerts:manage", "ai:upload", "locations:manage"} <= operator
    assert not ({"users:read", "users:create", "roles:create", "settings:manage"} & operator)
    assert viewer == {"dashboard:view", "history:view", "advisory:view"}
    assert viewer < operator < admin


def test_role_assignment_replaces_primary_role(db):
    admin_role = role_repo.get_role_by_name(db, "administrator")
    viewer_role = role_repo.get_role_by_name(db, "viewer")
    from app.core.security import hash_password
    from app.models.user import User

    user = User(username="roleuser", password_hash=hash_password("StrongPass!2026"))
    db.add(user)
    db.flush()
    role_repo.assign_user_role(db, user.id, viewer_role)
    db.commit()
    db.refresh(user)
    assert user.primary_role_name == "viewer"
    role_repo.assign_user_role(db, user.id, admin_role)
    db.commit()
    db.refresh(user)
    assert user.primary_role_name == "administrator"
    assert len(user.role_links) == 1


def test_session_expiration_filter(db):
    from app.core.security import hash_password
    from app.models.user import User

    user = User(username="sessionuser", password_hash=hash_password("StrongPass!2026"))
    db.add(user)
    db.flush()
    now = utcnow()
    active = AuthSession(
        session_key="active-key",
        user_id=user.id,
        refresh_token_hash="a" * 64,
        refresh_expires_at=now + timedelta(days=1),
    )
    expired = AuthSession(
        session_key="expired-key",
        user_id=user.id,
        refresh_token_hash="b" * 64,
        refresh_expires_at=now - timedelta(seconds=1),
    )
    db.add_all([active, expired])
    db.commit()
    keys = {item.session_key for item in session_repo.list_active_for_user(db, user.id)}
    assert keys == {"active-key"}


def test_revoked_session_not_listed(db):
    from app.core.security import hash_password
    from app.models.user import User

    user = User(username="revokeduser", password_hash=hash_password("StrongPass!2026"))
    db.add(user)
    db.flush()
    item = AuthSession(
        session_key="revoked-key",
        user_id=user.id,
        refresh_token_hash="c" * 64,
        refresh_expires_at=utcnow() + timedelta(days=1),
    )
    db.add(item)
    db.commit()
    session_repo.revoke_session(db, item, "test")
    db.commit()
    assert session_repo.list_active_for_user(db, user.id) == []
