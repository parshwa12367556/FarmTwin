"""Re-authentication checks for privileged M02 administrative actions (SEC-305)."""

from __future__ import annotations

from app.core.exceptions import AppError
from app.core.security import verify_password
from app.models.user import User


def require_administrator(actor: User) -> None:
    if actor.primary_role_name != "administrator":
        raise AppError(403, "forbidden")


def require_current_password(actor: User, current_password: str | None) -> None:
    if not current_password:
        raise AppError(403, "reauthentication_required")
    if not verify_password(current_password, actor.password_hash):
        raise AppError(403, "reauthentication_failed")
