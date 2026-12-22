"""Seed roles/permissions and controlled initial administrator creation.

No default administrator or hard-coded password exists (SEC-307).
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError
from app.core.security import hash_password, validate_password_strength
from app.models.permission import Permission
from app.models.role import Role, RolePermission
from app.models.user import User
from app.permissions.definitions import (
    PERMISSION_DEFINITIONS,
    ROLE_DEFINITIONS,
    ROLE_PERMISSIONS,
)
from app.repositories import role_repo, user_repo
from app.services import audit_service


def seed_roles_and_permissions(db: Session) -> None:
    """Idempotently create approved roles and permission mappings."""
    permission_objects: dict[str, Permission] = {
        permission.name: permission for permission in role_repo.list_permissions(db)
    }
    for item in PERMISSION_DEFINITIONS:
        if item["name"] not in permission_objects:
            permission = Permission(
                name=item["name"],
                resource=item["resource"],
                action=item["action"],
                description=item["description"],
            )
            db.add(permission)
            permission_objects[item["name"]] = permission
    db.flush()

    for role_name, details in ROLE_DEFINITIONS.items():
        role = role_repo.get_role_by_name(db, role_name)
        if role is None:
            role = Role(
                name=role_name,
                description=details["description"],
                is_system=details["is_system"],
                is_active=True,
            )
            db.add(role)
            db.flush()
        existing = {link.permission.name for link in role.permission_links}
        for permission_name in ROLE_PERMISSIONS[role_name]:
            if permission_name not in existing:
                db.add(
                    RolePermission(
                        role_id=role.id,
                        permission_id=permission_objects[permission_name].id,
                    )
                )
    db.flush()


def has_administrator(db: Session) -> bool:
    admin_role = role_repo.get_role_by_name(db, "administrator")
    if admin_role is None:
        return False
    for user in db.scalars(select(User).where(User.status == "active")).all():
        if any(link.role_id == admin_role.id for link in user.role_links):
            return True
    return False


def create_initial_admin(
    db: Session,
    *,
    username: str,
    password: str,
    email: str | None = None,
    full_name: str | None = None,
    settings: Settings | None = None,
) -> User:
    """Create the first administrator from an explicit setup step."""
    cfg = settings or get_settings()
    if user_repo.count_users(db) > 0 and has_administrator(db):
        raise AppError(409, "conflict")
    if user_repo.get_user_by_username(db, username):
        raise AppError(409, "conflict")
    if email and user_repo.get_user_by_email(db, email):
        raise AppError(409, "conflict")
    if len(username) < 3 or len(username) > 50:
        raise AppError(422, "validation_error")
    validate_password_strength(password, username, cfg)
    admin_role = role_repo.get_role_by_name(db, "administrator")
    if admin_role is None:
        raise AppError(500, "internal_error")
    user = User(
        username=username,
        email=email,
        full_name=full_name,
        password_hash=hash_password(password),
        status="active",
    )
    db.add(user)
    db.flush()
    role_repo.assign_user_role(db, user.id, admin_role)
    audit_service.record_event(
        db,
        "account_created",
        actor_user_id=user.id,
        target_user_id=user.id,
        metadata={"role": "administrator", "provisioning": "initial_admin_setup"},
    )
    db.commit()
    db.refresh(user)
    return user
