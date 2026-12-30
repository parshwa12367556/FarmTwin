"""User repository: parameterised SQLAlchemy queries only (SEC-325)."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.user import User


def get_user(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def get_user_by_username(db: Session, username: str) -> User | None:
    return db.scalars(select(User).where(User.username == username)).first()


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalars(select(User).where(User.email == email)).first()


def list_users(
    db: Session,
    *,
    limit: int,
    offset: int,
    status: str | None = None,
    search: str | None = None,
) -> tuple[list[User], int]:
    has_role = User.role_links.any()
    query = select(User).where(has_role)
    count_query = select(func.count(User.id)).where(has_role)
    if status:
        query = query.where(User.status == status)
        count_query = count_query.where(User.status == status)
    if search:
        pattern = f"%{search}%"
        condition = User.username.like(pattern) | User.email.like(pattern)
        query = query.where(condition)
        count_query = count_query.where(condition)
    total = db.scalar(count_query) or 0
    items = list(
        db.scalars(query.order_by(User.id).limit(limit).offset(offset)).unique().all()
    )
    return items, total


def add_user(db: Session, user: User) -> User:
    db.add(user)
    db.flush()
    return user


def count_users(db: Session) -> int:
    return db.scalar(select(func.count(User.id))) or 0
