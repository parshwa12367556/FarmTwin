"""Role and permission repository."""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.permission import Permission
from app.models.role import Role, RolePermission, UserRole


def get_role(db: Session, role_id: int) -> Role | None:
    return db.get(Role, role_id)


def get_role_by_name(db: Session, name: str) -> Role | None:
    return db.scalars(select(Role).where(Role.name == name)).first()


def list_roles(db: Session) -> list[Role]:
    return list(db.scalars(select(Role).order_by(Role.id)).unique().all())


def add_role(db: Session, role: Role) -> Role:
    db.add(role)
    db.flush()
    return role


def list_permissions(db: Session) -> list[Permission]:
    return list(db.scalars(select(Permission).order_by(Permission.name)).all())


def get_permissions_by_names(db: Session, names: list[str]) -> list[Permission]:
    if not names:
        return []
    return list(
        db.scalars(select(Permission).where(Permission.name.in_(names))).all()
    )


def assign_user_role(db: Session, user_id: int, role: Role) -> None:
    """The approved model gives each user exactly one primary role."""
    db.execute(delete(UserRole).where(UserRole.user_id == user_id))
    db.add(UserRole(user_id=user_id, role_id=role.id))
    db.flush()


def add_role_permission(db: Session, role_id: int, permission_id: int) -> None:
    db.add(RolePermission(role_id=role_id, permission_id=permission_id))


def replace_role_permissions(
    db: Session, role_id: int, permissions: list[Permission]
) -> None:
    db.execute(delete(RolePermission).where(RolePermission.role_id == role_id))
    for permission in permissions:
        db.add(RolePermission(role_id=role_id, permission_id=permission.id))
    db.flush()
