"""MFA credential repository."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.mfa import MfaCredential


def get_by_user_id(db: Session, user_id: int) -> MfaCredential | None:
    return db.scalars(
        select(MfaCredential).where(MfaCredential.user_id == user_id)
    ).first()


def add_credential(db: Session, credential: MfaCredential) -> MfaCredential:
    db.add(credential)
    db.flush()
    return credential


def delete_credential(db: Session, credential: MfaCredential) -> None:
    db.delete(credential)
    db.flush()
