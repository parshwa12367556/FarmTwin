"""Active session listing and revocation (M01.7)."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.models.session import AuthSession
from app.models.user import User
from app.repositories import session_repo
from app.services import audit_service


def list_sessions(db: Session, user: User) -> list[AuthSession]:
    return session_repo.list_active_for_user(db, user.id)


def get_owned_session(db: Session, user: User, session_key: str) -> AuthSession:
    auth_session = session_repo.get_by_session_key(db, session_key)
    if auth_session is None:
        raise AppError(404, "not_found")
    if auth_session.user_id != user.id:
        raise AppError(403, "forbidden")
    return auth_session


def revoke_session(
    db: Session,
    *,
    user: User,
    session_key: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    auth_session = get_owned_session(db, user, session_key)
    if auth_session.revoked_at is not None:
        return
    session_repo.revoke_session(db, auth_session, "revoked_by_user")
    audit_service.record_event(
        db,
        "session_revoked",
        actor_user_id=user.id,
        target_user_id=auth_session.user_id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"session": auth_session.session_key},
    )
    db.commit()
