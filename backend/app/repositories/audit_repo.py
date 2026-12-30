"""Append-only audit repository (SEC-351 / SEC-354).

Only insert is provided. No update or delete method exists. SQLite triggers
in the migration also block UPDATE and DELETE on the table.
"""

from __future__ import annotations

from sqlalchemy import cast, func, or_, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Session

from app.models.audit import AuthAuditEvent
from app.models.user import User


def _metadata_text(db: Session, key: str):
    """Extract a metadata string key on both SQLite and PostgreSQL."""
    if db.get_bind().dialect.name == "postgresql":
        return cast(AuthAuditEvent.metadata_json, JSONB)[key].astext
    return func.json_extract(AuthAuditEvent.metadata_json, f"$.{key}")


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


def list_activity_events(
    db: Session,
    *,
    limit: int,
    offset: int,
    event_types: list[str],
    event_type: str | None = None,
    user_id: int | None = None,
    robot_uids: list[str] | None = None,
    device_ids: list[str] | None = None,
) -> tuple[list[tuple[AuthAuditEvent, str | None]], int]:
    """List audit events for the dashboard activity feed (M03).

    When ``user_id`` is set, the row must involve that user or reference an
    accessible robot/device identifier stored in the safe metadata keys.
    Raw metadata is never returned to the caller.
    """
    conditions = []
    if event_type:
        conditions.append(AuthAuditEvent.event_type == event_type)
    else:
        conditions.append(AuthAuditEvent.event_type.in_(event_types))
    if user_id is not None:
        scope = [
            AuthAuditEvent.actor_user_id == user_id,
            AuthAuditEvent.target_user_id == user_id,
        ]
        if robot_uids:
            scope.append(_metadata_text(db, "robot_uid").in_(robot_uids))
        if device_ids:
            scope.append(_metadata_text(db, "device_id").in_(device_ids))
        conditions.append(or_(*scope))
    total = int(
        db.scalar(select(func.count(AuthAuditEvent.id)).where(*conditions)) or 0
    )
    rows = db.execute(
        select(AuthAuditEvent, User.username)
        .outerjoin(User, User.id == AuthAuditEvent.actor_user_id)
        .where(*conditions)
        .order_by(AuthAuditEvent.created_at.desc(), AuthAuditEvent.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return [(row[0], row[1] or row[0].username) for row in rows], total
