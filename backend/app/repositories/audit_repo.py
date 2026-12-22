"""Append-only audit repository (SEC-351 / SEC-354).

Only insert is provided. No update or delete method exists. SQLite triggers
in the migration also block UPDATE and DELETE on the table.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.audit import AuthAuditEvent


def add_event(db: Session, event: AuthAuditEvent) -> AuthAuditEvent:
    db.add(event)
    db.flush()
    return event


def list_events(db: Session, limit: int = 100, offset: int = 0) -> list[AuthAuditEvent]:
    return list(
        db.scalars(
            select(AuthAuditEvent)
            .order_by(AuthAuditEvent.id.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
