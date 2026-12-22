"""Password reset token repository."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.database.base import ensure_utc, utcnow
from app.models.password_reset import PasswordResetToken


def add_reset_token(db: Session, token: PasswordResetToken) -> PasswordResetToken:
    db.add(token)
    db.flush()
    return token


def get_by_hash(db: Session, token_hash: str) -> PasswordResetToken | None:
    return db.scalars(
        select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash)
    ).first()


def invalidate_unused_for_user(db: Session, user_id: int) -> None:
    tokens = db.scalars(
        select(PasswordResetToken).where(
            PasswordResetToken.user_id == user_id,
            PasswordResetToken.used_at.is_(None),
        )
    ).all()
    for token in tokens:
        token.used_at = utcnow()
    db.flush()


def mark_used(db: Session, token: PasswordResetToken) -> None:
    token.used_at = utcnow()
    db.flush()
