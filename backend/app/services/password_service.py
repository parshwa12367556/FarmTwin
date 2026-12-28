"""Password change and reset workflows (M01.5)."""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.security import (
    generate_password_reset_token,
    hash_password,
    hash_token,
    hash_token_legacy,
    validate_password_strength,
    verify_password,
)
from app.core.exceptions import validation_error
from app.database.base import ensure_utc, utcnow
from app.models.password_reset import PasswordResetToken
from app.models.user import PasswordHistory, User
from app.repositories import reset_repo, session_repo, user_repo
from app.services import audit_service


def _check_reuse(db: Session, user: User, new_password: str) -> None:
    settings = get_settings()
    if verify_password(new_password, user.password_hash):
        raise validation_error("new_password", "Password was used recently")
    history = list(
        db.scalars(
            select(PasswordHistory)
            .where(PasswordHistory.user_id == user.id)
            .order_by(PasswordHistory.id.desc())
            .limit(settings.password_history_count)
        ).all()
    )
    for item in history:
        if verify_password(new_password, item.password_hash):
            raise validation_error("new_password", "Password was used recently")


def _set_new_password(db: Session, user: User, new_password: str) -> None:
    history = PasswordHistory(
        user_id=user.id, password_hash=user.password_hash
    )
    db.add(history)
    db.flush()
    # Keep only the configured number of previous hashes.
    settings = get_settings()
    old_rows = list(
        db.scalars(
            select(PasswordHistory)
            .where(PasswordHistory.user_id == user.id)
            .order_by(PasswordHistory.id.desc())
        ).all()
    )
    for stale in old_rows[settings.password_history_count :]:
        db.delete(stale)
    user.password_hash = hash_password(new_password)
    user.password_changed_at = utcnow()
    db.flush()


def change_password(
    db: Session,
    *,
    user: User,
    current_password: str,
    new_password: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    settings = get_settings()
    if not verify_password(current_password, user.password_hash):
        raise AppError(403, "reauthentication_failed")
    if verify_password(new_password, user.password_hash):
        raise validation_error("new_password", "Password was used recently")
    validate_password_strength(new_password, user.username, settings)
    _check_reuse(db, user, new_password)
    _set_new_password(db, user, new_password)
    reset_repo.invalidate_unused_for_user(db, user.id)
    revoked = session_repo.revoke_all_for_user(db, user.id, "password_changed")
    audit_service.record_event(
        db,
        "password_changed",
        actor_user_id=user.id,
        target_user_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"sessions_revoked": revoked},
    )
    db.commit()


def forgot_password(
    db: Session,
    *,
    username: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> str | None:
    """Issue a single-use reset token. Response is identical for all users.

    Returns the plaintext token only when FT_EXPOSE_RESET_TOKEN is true
    (local demo/test). In production the token must be delivered by an
    approved channel (not in scope for M01).
    """
    settings = get_settings()
    user = user_repo.get_user_by_username(db, username.strip())
    token_to_return: str | None = None
    if user is not None and user.status == "active":
        reset_repo.invalidate_unused_for_user(db, user.id)
        raw_token = generate_password_reset_token()
        reset_repo.add_reset_token(
            db,
            PasswordResetToken(
                user_id=user.id,
                token_hash=hash_token(raw_token),
                expires_at=utcnow() + timedelta(minutes=settings.reset_token_minutes),
                requested_ip=ip_address,
            ),
        )
        audit_service.record_event(
            db,
            "password_reset_requested",
            target_user_id=user.id,
            username=username,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        if settings.expose_reset_token:
            token_to_return = raw_token
    db.commit()
    return token_to_return


def reset_password(
    db: Session,
    *,
    token: str,
    new_password: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    settings = get_settings()
    token_hash = hash_token(token, settings)
    legacy_hash = hash_token_legacy(token)
    token_row = reset_repo.get_by_hash(db, token_hash)
    if token_row is None and legacy_hash != token_hash:
        token_row = reset_repo.get_by_hash(db, legacy_hash)
    now = utcnow()
    if (
        token_row is None
        or token_row.used_at is not None
        or (ensure_utc(token_row.expires_at) or now) <= now
    ):
        raise AppError(401, "invalid_reset_token")
    if token_row.token_hash == legacy_hash and token_hash != legacy_hash:
        token_row.token_hash = token_hash
    user = user_repo.get_user(db, token_row.user_id)
    if user is None or user.status != "active":
        raise AppError(401, "invalid_reset_token")
    validate_password_strength(new_password, user.username, settings)
    _check_reuse(db, user, new_password)
    token_row.used_at = now
    reset_repo.invalidate_unused_for_user(db, user.id)
    _set_new_password(db, user, new_password)
    user.failed_login_attempts = 0
    user.failed_login_first_at = None
    user.locked_until = None
    revoked = session_repo.revoke_all_for_user(db, user.id, "password_reset")
    audit_service.record_event(
        db,
        "password_reset_completed",
        actor_user_id=user.id,
        target_user_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"sessions_revoked": revoked},
    )
    db.commit()
