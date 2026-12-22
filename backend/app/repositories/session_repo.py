"""Authentication session repository."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.database.base import ensure_utc, utcnow
from app.models.session import AuthSession


def add_session(db: Session, session: AuthSession) -> AuthSession:
    db.add(session)
    db.flush()
    return session


def get_by_session_key(db: Session, session_key: str) -> AuthSession | None:
    return db.scalars(
        select(AuthSession).where(AuthSession.session_key == session_key)
    ).first()


def get_by_refresh_hash(db: Session, token_hash: str) -> AuthSession | None:
    return db.scalars(
        select(AuthSession).where(AuthSession.refresh_token_hash == token_hash)
    ).first()


def list_active_for_user(db: Session, user_id: int) -> list[AuthSession]:
    now = utcnow()
    rows = db.scalars(
        select(AuthSession)
        .where(
            AuthSession.user_id == user_id,
            AuthSession.revoked_at.is_(None),
        )
        .order_by(AuthSession.created_at.desc())
    ).all()
    return [row for row in rows if (ensure_utc(row.refresh_expires_at) or now) > now]


def count_active_for_user(db: Session, user_id: int) -> int:
    return len(list_active_for_user(db, user_id))


def remove_oldest_sessions(db: Session, user_id: int, keep: int) -> None:
    active = list_active_for_user(db, user_id)
    for old in active[keep:]:
        old.revoked_at = utcnow()
        old.revoked_reason = "session_limit"
    db.flush()


def revoke_session(db: Session, session: AuthSession, reason: str) -> None:
    if session.revoked_at is None:
        session.revoked_at = utcnow()
        session.revoked_reason = reason
    db.flush()


def revoke_all_for_user(
    db: Session, user_id: int, reason: str, *, except_session_id: int | None = None
) -> int:
    query = select(AuthSession).where(
        AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None)
    )
    sessions = list(db.scalars(query).all())
    changed = 0
    for item in sessions:
        if except_session_id is not None and item.id == except_session_id:
            continue
        item.revoked_at = utcnow()
        item.revoked_reason = reason
        changed += 1
    db.flush()
    return changed


def count_sessions(db: Session) -> int:
    return db.scalar(select(func.count(AuthSession.id))) or 0
