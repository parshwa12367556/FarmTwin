"""Authentication and permission dependencies (default deny).

Every protected route resolves the bearer token, checks that the session is
active, checks that the account and role are active, then checks the required
permission from the database role-permission mapping.
"""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.exceptions import AppError
from app.core.security import decode_access_token
from app.database.base import ensure_utc, utcnow
from app.database.session import get_db
from app.models.role import Role
from app.models.session import AuthSession
from app.models.user import User
from app.repositories import session_repo, user_repo
from sqlalchemy.orm import Session

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class AuthContext:
    user: User
    session: AuthSession
    role: Role
    permissions: set[str]
    claims: dict


def _unauthorized() -> AppError:
    return AppError(401, "unauthorized", headers={"WWW-Authenticate": "Bearer"})


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> AuthContext:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized()
    claims = decode_access_token(credentials.credentials)
    session_key = str(claims.get("sid", ""))
    try:
        user_id = int(claims.get("sub", ""))
    except (TypeError, ValueError) as exc:
        raise _unauthorized() from exc

    auth_session = session_repo.get_by_session_key(db, session_key)
    now = utcnow()
    if (
        auth_session is None
        or auth_session.user_id != user_id
        or auth_session.revoked_at is not None
        or (ensure_utc(auth_session.refresh_expires_at) or now) <= now
    ):
        raise _unauthorized()

    user = user_repo.get_user(db, user_id)
    if user is None or user.status != "active":
        raise _unauthorized()
    if not user.role_links:
        raise AppError(403, "forbidden")
    role = user.role_links[0].role
    if not role.is_active:
        raise AppError(403, "forbidden")
    permissions = set(role.permission_names)
    return AuthContext(
        user=user,
        session=auth_session,
        role=role,
        permissions=permissions,
        claims=claims,
    )


def require_permission(permission_name: str):
    def _checker(ctx: AuthContext = Depends(get_current_user)) -> AuthContext:
        if permission_name not in ctx.permissions:
            raise AppError(403, "forbidden")
        return ctx

    return _checker
