"""Role and permission management service (M01.3 / M01.4)."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError, validation_error
from app.core.security import verify_password
from app.models.permission import Permission
from app.models.role import Role
from app.models.user import User
from app.repositories import role_repo
from app.services import audit_service


def _require_admin_password(actor: User, password: str | None) -> None:
    if not password:
        raise AppError(403, "reauthentication_required")
    if not verify_password(password, actor.password_hash):
        raise AppError(403, "reauthentication_failed")


def list_roles(db: Session) -> list[Role]:
    return role_repo.list_roles(db)


def get_role(db: Session, role_id: int) -> Role:
    role = role_repo.get_role(db, role_id)
    if role is None:
        raise AppError(404, "not_found")
    return role


def list_permissions(db: Session) -> list[Permission]:
    return role_repo.list_permissions(db)


def create_role(
    db: Session,
    *,
    actor: User,
    name: str,
    description: str | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> Role:
    settings = get_settings()
    if not settings.allow_custom_roles:
        raise AppError(403, "forbidden")
    normalized = name.strip().lower()
    if role_repo.get_role_by_name(db, normalized) is not None:
        raise AppError(
            409,
            "conflict",
            errors=[{"field": "name", "message": "Role already exists"}],
        )
    role = Role(
        name=normalized,
        description=description,
        is_system=False,
        is_active=True,
    )
    db.add(role)
    db.flush()
    audit_service.record_event(
        db,
        "role_created",
        actor_user_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"role": role.name},
    )
    db.commit()
    db.refresh(role)
    return role


def update_role(
    db: Session,
    *,
    actor: User,
    role_id: int,
    description: str | None | object = ...,
    is_active: bool | None = None,
    current_password: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> Role:
    role = get_role(db, role_id)
    _require_admin_password(actor, current_password)
    changed: list[str] = []
    if description is not ... and role.description != description:
        role.description = description
        changed.append("description")
    if is_active is not None and role.is_active != is_active:
        if role.is_system and not is_active:
            raise validation_error("is_active", "System roles cannot be deactivated")
        role.is_active = is_active
        changed.append("is_active")
    if changed:
        audit_service.record_event(
            db,
            "role_updated",
            actor_user_id=actor.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={"role": role.name, "changed_fields": changed},
        )
    db.commit()
    db.refresh(role)
    return role


def get_role_permissions(db: Session, role_id: int) -> Role:
    return get_role(db, role_id)


def set_role_permissions(
    db: Session,
    *,
    actor: User,
    role_id: int,
    permission_names: list[str],
    current_password: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> Role:
    role = get_role(db, role_id)
    _require_admin_password(actor, current_password)
    unique_names = sorted(set(permission_names))
    permissions = role_repo.get_permissions_by_names(db, unique_names)
    found = {item.name for item in permissions}
    missing = [name for name in unique_names if name not in found]
    if missing:
        raise AppError(
            422,
            "validation_error",
            errors=[
                {"field": "permissions", "message": f"Unknown permission: {name}"}
                for name in missing
            ],
        )
    old_names = role.permission_names
    role_repo.replace_role_permissions(db, role.id, permissions)
    audit_service.record_event(
        db,
        "role_permissions_updated",
        actor_user_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={
            "role": role.name,
            "old_permissions": old_names,
            "new_permissions": sorted(found),
        },
    )
    db.commit()
    db.refresh(role)
    return role
