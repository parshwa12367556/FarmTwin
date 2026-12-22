"""M01 HTTP endpoints: authentication, users, roles, permissions, sessions, MFA."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.core.cookies import client_ip_from_request, user_agent_from_request
from app.core.rate_limit import enforce_login_rate_limit
from app.database.session import get_db
from app.permissions.dependencies import (
    AuthContext,
    get_current_user,
    require_permission,
)
from app.schemas.auth import (
    LoginRequest,
    MfaDisableRequest,
    MfaEnrollResponse,
    MfaStatusResponse,
    MfaVerifyRequest,
    PasswordChangeRequest,
    PasswordForgotRequest,
    PasswordForgotResponse,
    PasswordResetRequest,
    RefreshRequest,
    SessionListResponse,
    SessionResponse,
    TokenResponse,
    UserMe,
)
from app.schemas.common import MessageResponse
from app.schemas.role import (
    PermissionListResponse,
    PermissionResponse,
    RoleCreateRequest,
    RoleListResponse,
    RolePermissionsResponse,
    RolePermissionsUpdateRequest,
    RoleResponse,
    RoleUpdateRequest,
)
from app.schemas.user import (
    AdminPasswordRequest,
    UserCreateRequest,
    UserListResponse,
    UserResponse,
    UserStatusUpdateRequest,
    UserUpdateRequest,
)
from app.services import (
    auth_service,
    mfa_service,
    password_service,
    role_service,
    session_service,
    user_service,
)

router = APIRouter()


def _session_response(auth_session, current_key: str | None) -> SessionResponse:
    return SessionResponse(
        id=auth_session.session_key,
        created_at=auth_session.created_at,
        last_used_at=auth_session.last_used_at,
        expires_at=auth_session.refresh_expires_at,
        ip_address=auth_session.ip_address,
        user_agent=auth_session.user_agent,
        is_current=auth_session.session_key == current_key,
    )


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------


@router.post("/auth/login", response_model=TokenResponse, tags=["M01 Authentication"])
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    client_ip = client_ip_from_request(request)
    enforce_login_rate_limit(client_ip)
    return auth_service.login(
        db,
        username=payload.username,
        password=payload.password,
        mfa_code=payload.mfa_code,
        ip_address=client_ip,
        user_agent=user_agent_from_request(request),
    )


@router.post(
    "/auth/logout", response_model=MessageResponse, tags=["M01 Authentication"]
)
def logout(
    request: Request,
    ctx: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    auth_service.logout(
        db,
        user=ctx.user,
        auth_session=ctx.session,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )
    return MessageResponse(message="Logged out")


@router.post(
    "/auth/refresh", response_model=TokenResponse, tags=["M01 Authentication"]
)
def refresh(payload: RefreshRequest, request: Request, db: Session = Depends(get_db)):
    return auth_service.refresh(
        db,
        refresh_token=payload.refresh_token,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )


@router.post(
    "/auth/password/change",
    response_model=MessageResponse,
    tags=["M01 Authentication"],
)
def change_password(
    payload: PasswordChangeRequest,
    request: Request,
    ctx: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    password_service.change_password(
        db,
        user=ctx.user,
        current_password=payload.current_password,
        new_password=payload.new_password,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )
    return MessageResponse(message="Password changed; log in again")


@router.post(
    "/auth/password/forgot",
    response_model=PasswordForgotResponse,
    tags=["M01 Authentication"],
)
def forgot_password(
    payload: PasswordForgotRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    token = password_service.forgot_password(
        db,
        username=payload.username,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )
    return PasswordForgotResponse(
        message="If the account exists, a reset token has been issued",
        reset_token=token,
    )


@router.post(
    "/auth/password/reset",
    response_model=MessageResponse,
    tags=["M01 Authentication"],
)
def reset_password(
    payload: PasswordResetRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    password_service.reset_password(
        db,
        token=payload.token,
        new_password=payload.new_password,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )
    return MessageResponse(message="Password reset complete")


@router.get("/auth/me", response_model=UserMe, tags=["M01 Authentication"])
def me(ctx: AuthContext = Depends(get_current_user)):
    return auth_service.build_user_me(ctx.user)


@router.get(
    "/auth/sessions",
    response_model=SessionListResponse,
    tags=["M01 Sessions"],
)
def list_sessions(
    ctx: AuthContext = Depends(get_current_user), db: Session = Depends(get_db)
):
    sessions = session_service.list_sessions(db, ctx.user)
    return SessionListResponse(
        items=[_session_response(item, ctx.session.session_key) for item in sessions],
        total=len(sessions),
    )


@router.delete(
    "/auth/sessions/{session_id}",
    response_model=MessageResponse,
    tags=["M01 Sessions"],
)
def revoke_session(
    session_id: str,
    request: Request,
    ctx: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session_service.revoke_session(
        db,
        user=ctx.user,
        session_key=session_id,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )
    return MessageResponse(message="Session revoked")


# ---------------------------------------------------------------------------
# MFA
# ---------------------------------------------------------------------------


@router.post(
    "/auth/mfa/enroll",
    response_model=MfaEnrollResponse,
    tags=["M01 MFA"],
)
def enroll_mfa(
    ctx: AuthContext = Depends(get_current_user), db: Session = Depends(get_db)
):
    secret, uri, recovery_codes = mfa_service.enroll(db, ctx.user)
    return MfaEnrollResponse(
        secret=secret, otpauth_uri=uri, recovery_codes=recovery_codes
    )


@router.post(
    "/auth/mfa/verify",
    response_model=MfaStatusResponse,
    tags=["M01 MFA"],
)
def verify_mfa(
    payload: MfaVerifyRequest,
    ctx: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mfa_service.verify_enrollment(db, ctx.user, payload.code)
    return MfaStatusResponse(enabled=True)


@router.post(
    "/auth/mfa/disable",
    response_model=MfaStatusResponse,
    tags=["M01 MFA"],
)
def disable_mfa(
    payload: MfaDisableRequest,
    ctx: AuthContext = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mfa_service.disable(db, ctx.user, payload.current_password, payload.code)
    return MfaStatusResponse(enabled=False)


# ---------------------------------------------------------------------------
# User management
# ---------------------------------------------------------------------------


@router.post(
    "/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["M01 Users"],
)
def create_user(
    payload: UserCreateRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permission("users:create")),
    db: Session = Depends(get_db),
):
    user = user_service.create_user(
        db,
        actor=ctx.user,
        username=payload.username,
        email=str(payload.email) if payload.email else None,
        full_name=payload.full_name,
        password=payload.password,
        role_name=payload.role,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )
    return UserResponse.model_validate(user)


@router.get(
    "/users",
    response_model=UserListResponse,
    tags=["M01 Users"],
)
def list_users(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    status_filter: str | None = Query(default=None, alias="status", max_length=20),
    search: str | None = Query(default=None, max_length=50),
    ctx: AuthContext = Depends(require_permission("users:read")),
    db: Session = Depends(get_db),
):
    items, total = user_service.list_users(
        db, limit=limit, offset=offset, status=status_filter, search=search
    )
    return UserListResponse(
        items=[UserResponse.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/users/{user_id}",
    response_model=UserResponse,
    tags=["M01 Users"],
)
def get_user(
    user_id: int,
    ctx: AuthContext = Depends(require_permission("users:read")),
    db: Session = Depends(get_db),
):
    return UserResponse.model_validate(user_service.get_user(db, user_id))


@router.patch(
    "/users/{user_id}",
    response_model=UserResponse,
    tags=["M01 Users"],
)
def update_user(
    user_id: int,
    payload: UserUpdateRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permission("users:update")),
    db: Session = Depends(get_db),
):
    data = payload.model_dump(exclude_unset=True)
    email = str(data["email"]) if data.get("email") else None if "email" in data else ...
    full_name = data.get("full_name") if "full_name" in data else ...
    user = user_service.update_user(
        db,
        actor=ctx.user,
        user_id=user_id,
        email=email,
        full_name=full_name,
        role_name=data.get("role"),
        current_password=data.get("current_password"),
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )
    return UserResponse.model_validate(user)


@router.patch(
    "/users/{user_id}/status",
    response_model=UserResponse,
    tags=["M01 Users"],
)
def update_user_status(
    user_id: int,
    payload: UserStatusUpdateRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permission("users:update")),
    db: Session = Depends(get_db),
):
    user = user_service.update_status(
        db,
        actor=ctx.user,
        user_id=user_id,
        status=payload.status,
        current_password=payload.current_password,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )
    return UserResponse.model_validate(user)


@router.delete(
    "/users/{user_id}",
    response_model=MessageResponse,
    tags=["M01 Users"],
)
def delete_user(
    user_id: int,
    payload: AdminPasswordRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permission("users:delete")),
    db: Session = Depends(get_db),
):
    user_service.delete_user(
        db,
        actor=ctx.user,
        user_id=user_id,
        current_password=payload.current_password,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )
    return MessageResponse(message="User account deleted")


# ---------------------------------------------------------------------------
# Roles and permissions
# ---------------------------------------------------------------------------


@router.get(
    "/roles",
    response_model=RoleListResponse,
    tags=["M01 Roles"],
)
def list_roles(
    ctx: AuthContext = Depends(require_permission("roles:read")),
    db: Session = Depends(get_db),
):
    roles = role_service.list_roles(db)
    return RoleListResponse(
        items=[RoleResponse.model_validate(role) for role in roles],
        total=len(roles),
    )


@router.post(
    "/roles",
    response_model=RoleResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["M01 Roles"],
)
def create_role(
    payload: RoleCreateRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permission("roles:create")),
    db: Session = Depends(get_db),
):
    role = role_service.create_role(
        db,
        actor=ctx.user,
        name=payload.name,
        description=payload.description,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )
    return RoleResponse.model_validate(role)


@router.get(
    "/roles/{role_id}",
    response_model=RoleResponse,
    tags=["M01 Roles"],
)
def get_role(
    role_id: int,
    ctx: AuthContext = Depends(require_permission("roles:read")),
    db: Session = Depends(get_db),
):
    return RoleResponse.model_validate(role_service.get_role(db, role_id))


@router.patch(
    "/roles/{role_id}",
    response_model=RoleResponse,
    tags=["M01 Roles"],
)
def update_role(
    role_id: int,
    payload: RoleUpdateRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permission("roles:update")),
    db: Session = Depends(get_db),
):
    data = payload.model_dump(exclude_unset=True)
    description = data.get("description") if "description" in data else ...
    role = role_service.update_role(
        db,
        actor=ctx.user,
        role_id=role_id,
        description=description,
        is_active=data.get("is_active"),
        current_password=data.get("current_password"),
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )
    return RoleResponse.model_validate(role)


@router.get(
    "/permissions",
    response_model=PermissionListResponse,
    tags=["M01 Permissions"],
)
def list_permissions(
    ctx: AuthContext = Depends(require_permission("permissions:read")),
    db: Session = Depends(get_db),
):
    permissions = role_service.list_permissions(db)
    return PermissionListResponse(
        items=[PermissionResponse.model_validate(item) for item in permissions],
        total=len(permissions),
    )


@router.get(
    "/roles/{role_id}/permissions",
    response_model=RolePermissionsResponse,
    tags=["M01 Permissions"],
)
def get_role_permissions(
    role_id: int,
    ctx: AuthContext = Depends(require_permission("roles:read")),
    db: Session = Depends(get_db),
):
    role = role_service.get_role_permissions(db, role_id)
    return RolePermissionsResponse(
        role_id=role.id, role=role.name, permissions=role.permission_names
    )


@router.put(
    "/roles/{role_id}/permissions",
    response_model=RolePermissionsResponse,
    tags=["M01 Permissions"],
)
def put_role_permissions(
    role_id: int,
    payload: RolePermissionsUpdateRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permission("roles:manage_permissions")),
    db: Session = Depends(get_db),
):
    role = role_service.set_role_permissions(
        db,
        actor=ctx.user,
        role_id=role_id,
        permission_names=payload.permissions,
        current_password=payload.current_password,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )
    return RolePermissionsResponse(
        role_id=role.id, role=role.name, permissions=role.permission_names
    )
