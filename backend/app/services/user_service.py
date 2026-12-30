"""User account management service (M01.1)."""

from __future__ import annotations

import secrets

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError, validation_error
from app.core.security import hash_password, validate_password_strength, verify_password
from app.database.base import utcnow
from app.models.user import User
from app.permissions.definitions import APPROVED_ROLE_NAMES
from app.repositories import mfa_repo, reset_repo, role_repo, session_repo, user_repo
from app.schemas.auth import UserMe
from app.services import audit_service
from app.services.auth_service import build_user_me


def _to_response(user: User) -> UserMe:
    return build_user_me(user)


def _require_role(db: Session, role_name: str):
    settings = get_settings()
    role = role_repo.get_role_by_name(db, role_name.strip())
    if role is None:
        raise validation_error("role", "Unknown role")
    if not settings.allow_custom_roles and role.name.lower() not in APPROVED_ROLE_NAMES:
        raise validation_error("role", "Unknown role")
    if not role.is_active:
        raise validation_error("role", "Role is not active")
    return role


def _verify_admin_password(actor: User, password: str | None) -> None:
    if not password:
        raise AppError(403, "reauthentication_required")
    if not verify_password(password, actor.password_hash):
        raise AppError(403, "reauthentication_failed")


def create_user(
    db: Session,
    *,
    actor: User,
    username: str,
    email: str | None,
    full_name: str | None,
    password: str,
    role_name: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> User:
    settings = get_settings()
    username = username.strip()
    role = _require_role(db, role_name)
    if user_repo.get_user_by_username(db, username) is not None:
        raise AppError(
            409,
            "conflict",
            errors=[{"field": "username", "message": "Username already exists"}],
        )
    if email and user_repo.get_user_by_email(db, email) is not None:
        raise AppError(
            409,
            "conflict",
            errors=[{"field": "email", "message": "Email already exists"}],
        )
    validate_password_strength(password, username, settings)
    user = User(
        username=username,
        email=email,
        full_name=full_name,
        password_hash=hash_password(password),
        status="active",
    )
    db.add(user)
    db.flush()
    role_repo.assign_user_role(db, user.id, role)
    audit_service.record_event(
        db,
        "account_created",
        actor_user_id=actor.id,
        target_user_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"role": role.name},
    )
    db.commit()
    db.refresh(user)
    return user


def list_users(
    db: Session,
    *,
    limit: int,
    offset: int,
    status: str | None = None,
    search: str | None = None,
) -> tuple[list[User], int]:
    return user_repo.list_users(
        db, limit=limit, offset=offset, status=status, search=search
    )


def get_user(db: Session, user_id: int) -> User:
    user = user_repo.get_user(db, user_id)
    if user is None or user.status == "deleted" or not user.role:
        raise AppError(404, "not_found")
    return user


def update_user(
    db: Session,
    *,
    actor: User,
    user_id: int,
    email: str | None | object = ...,
    full_name: str | None | object = ...,
    role_name: str | None = None,
    current_password: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> User:
    user = get_user(db, user_id)
    fields_set = set()
    if email is not ...:
        fields_set.add("email")
    if full_name is not ...:
        fields_set.add("full_name")

    if role_name is not None:
        role = _require_role(db, role_name)
        current_role_name = user.primary_role_name
        if role.name != current_role_name:
            _verify_admin_password(actor, current_password)
            if actor.id == user.id:
                raise AppError(403, "forbidden")
            old_role = current_role_name
            role_repo.assign_user_role(db, user.id, role)
            audit_service.record_event(
                db,
                "role_assigned",
                actor_user_id=actor.id,
                target_user_id=user.id,
                ip_address=ip_address,
                user_agent=user_agent,
                metadata={"old_role": old_role, "new_role": role.name},
            )

    changed: dict[str, list] = {}
    if "email" in fields_set:
        new_email = email if email else None
        if new_email and new_email.lower() != (user.email or "").lower():
            existing = user_repo.get_user_by_email(db, new_email)
            if existing is not None and existing.id != user.id:
                raise AppError(
                    409,
                    "conflict",
                    errors=[{"field": "email", "message": "Email already exists"}],
                )
        if user.email != new_email:
            changed["email"] = [user.email, new_email]
            user.email = new_email
    if "full_name" in fields_set:
        new_full_name = full_name if full_name else None
        if user.full_name != new_full_name:
            changed["full_name"] = [user.full_name, new_full_name]
            user.full_name = new_full_name

    if changed:
        audit_service.record_event(
            db,
            "account_updated",
            actor_user_id=actor.id,
            target_user_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={"changed_fields": sorted(changed.keys())},
        )
    db.commit()
    db.refresh(user)
    return user


def update_status(
    db: Session,
    *,
    actor: User,
    user_id: int,
    status: str,
    current_password: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> User:
    if status not in ("active", "disabled", "suspended"):
        raise validation_error("status", "Invalid status")
    user = get_user(db, user_id)
    _verify_admin_password(actor, current_password)
    if actor.id == user.id:
        raise AppError(403, "forbidden")
    old_status = user.status
    if old_status == status:
        return user
    user.status = status
    if status != "active":
        session_repo.revoke_all_for_user(db, user.id, f"account_{status}")
    else:
        user.failed_login_attempts = 0
        user.failed_login_first_at = None
        user.locked_until = None
    audit_service.record_event(
        db,
        "account_status_changed",
        actor_user_id=actor.id,
        target_user_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"old_status": old_status, "new_status": status},
    )
    db.commit()
    db.refresh(user)
    return user


def delete_user(
    db: Session,
    *,
    actor: User,
    user_id: int,
    current_password: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    """Soft delete and anonymise personal data (SEC-349)."""
    user = get_user(db, user_id)
    _verify_admin_password(actor, current_password)
    if actor.id == user.id:
        raise AppError(403, "forbidden")
    old_status = user.status
    user.status = "deleted"
    user.deleted_at = utcnow()
    user.username = f"deleted_user_{user.id}"
    user.email = None
    user.full_name = None
    # Replace the hash with a random unverifiable value.
    user.password_hash = hash_password(secrets.token_urlsafe(32))
    session_repo.revoke_all_for_user(db, user.id, "account_deleted")
    reset_repo.invalidate_unused_for_user(db, user.id)
    credential = mfa_repo.get_by_user_id(db, user.id)
    if credential is not None:
        mfa_repo.delete_credential(db, credential)
    audit_service.record_event(
        db,
        "account_deleted",
        actor_user_id=actor.id,
        target_user_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"old_status": old_status},
    )
    db.commit()
