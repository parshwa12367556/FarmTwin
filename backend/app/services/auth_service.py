"""Login, token refresh and logout logic (M01.2 / M01.7)."""

from __future__ import annotations

import uuid
from datetime import timedelta

from sqlalchemy import case, or_, update
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError
from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_refresh_token,
    hash_token,
    hash_token_legacy,
    verify_dummy_password,
    verify_password,
)
from app.database.base import ensure_utc, utcnow
from app.models.session import AuthSession
from app.models.user import User
from app.repositories import session_repo, user_repo
from app.services import audit_service, mfa_service
from app.schemas.auth import TokenResponse, UserMe


def build_user_me(user: User) -> UserMe:
    role_name = user.primary_role_name or ""
    permissions: list[str] = []
    if user.role_links:
        permissions = user.role_links[0].role.permission_names
    return UserMe(
        id=user.id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        role=role_name,
        permissions=permissions,
        status=user.status,
        mfa_enabled=bool(user.mfa and user.mfa.is_enabled),
        last_login_at=user.last_login_at,
        created_at=user.created_at,
    )


def _issue_tokens(
    db: Session,
    user: User,
    auth_session: AuthSession,
    refresh_token: str,
    settings: Settings,
) -> TokenResponse:
    role_name = user.primary_role_name
    if not role_name:
        raise AppError(403, "forbidden")
    access_token, expires_in = create_access_token(
        user_id=user.id,
        username=user.username,
        role=role_name,
        session_key=auth_session.session_key,
        settings=settings,
    )
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=expires_in,
        user=build_user_me(user),
    )


def _fail_login(
    db: Session,
    *,
    username: str,
    ip_address: str | None,
    user_agent: str | None,
    user: User | None,
    reason: str,
    error_status: int = 401,
    error_code: str = "invalid_credentials",
    lock_triggered: bool = False,
) -> None:
    audit_service.record_event(
        db,
        "login_failed",
        actor_user_id=user.id if user else None,
        target_user_id=user.id if user else None,
        username=username,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"reason": reason},
    )
    if lock_triggered and user is not None:
        audit_service.record_event(
            db,
            "login_locked",
            actor_user_id=user.id,
            target_user_id=user.id,
            username=username,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={"locked_until": user.locked_until.isoformat() if user.locked_until else None},
        )
    db.commit()
    headers = {}
    if error_code == "too_many_attempts" and user is not None and user.locked_until:
        remaining = max(
            1, int((ensure_utc(user.locked_until) - utcnow()).total_seconds())
        )
        headers["Retry-After"] = str(remaining)
    raise AppError(error_status, error_code, headers=headers)


def _register_failed_attempt(db: Session, user: User, cfg: Settings, now) -> bool:
    """Atomically increment the failed-login counter for concurrent attempts.

    A plain read-modify-write loses increments when two failed logins run at
    the same time, which can bypass lockout. The SQL UPDATE reads and writes
    the counter in one statement; SQLite serializes writers.
    """
    cutoff = now - timedelta(minutes=cfg.failure_window_minutes)
    new_window = or_(
        User.failed_login_first_at.is_(None),
        User.failed_login_first_at < cutoff,
    )
    db.execute(
        update(User)
        .where(User.id == user.id)
        .values(
            failed_login_attempts=case(
                (new_window, 1),
                else_=User.failed_login_attempts + 1,
            ),
            failed_login_first_at=case(
                (new_window, now),
                else_=User.failed_login_first_at,
            ),
        )
    )
    db.flush()
    db.refresh(user)
    lock_triggered = False
    if user.failed_login_attempts >= cfg.max_failed_logins:
        user.locked_until = now + timedelta(minutes=cfg.lockout_minutes)
        db.flush()
        lock_triggered = True
    return lock_triggered


def login(
    db: Session,
    *,
    username: str,
    password: str,
    mfa_code: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
    settings: Settings | None = None,
) -> TokenResponse:
    cfg = settings or get_settings()
    user = user_repo.get_user_by_username(db, username.strip())

    if user is None or user.status != "active":
        verify_dummy_password(password)
        _fail_login(
            db,
            username=username,
            ip_address=ip_address,
            user_agent=user_agent,
            user=user,
            reason="unknown_user" if user is None else "account_not_active",
        )

    if user is None:
        raise AppError(401, "invalid_credentials")
    now = utcnow()
    locked_until = ensure_utc(user.locked_until)
    if locked_until and locked_until > now:
        _fail_login(
            db,
            username=username,
            ip_address=ip_address,
            user_agent=user_agent,
            user=user,
            reason="account_locked",
            error_status=429,
            error_code="too_many_attempts",
        )

    if not verify_password(password, user.password_hash):
        lock_triggered = _register_failed_attempt(db, user, cfg, now)
        _fail_login(
            db,
            username=username,
            ip_address=ip_address,
            user_agent=user_agent,
            user=user,
            reason="bad_password",
            error_status=429 if lock_triggered else 401,
            error_code="too_many_attempts" if lock_triggered else "invalid_credentials",
            lock_triggered=lock_triggered,
        )

    # Password is correct.
    role_name = user.primary_role_name
    if not role_name or not user.role_links[0].role.is_active:
        _fail_login(
            db,
            username=username,
            ip_address=ip_address,
            user_agent=user_agent,
            user=user,
            reason="role_inactive",
        )

    mfa_enabled = bool(user.mfa and user.mfa.is_enabled)
    if mfa_enabled:
        if not mfa_code:
            _fail_login(
                db,
                username=username,
                ip_address=ip_address,
                user_agent=user_agent,
                user=user,
                reason="mfa_required",
                error_status=401,
                error_code="mfa_required",
            )
        if not mfa_service.verify_code(db, user, mfa_code):
            lock_triggered = _register_failed_attempt(db, user, cfg, now)
            _fail_login(
                db,
                username=username,
                ip_address=ip_address,
                user_agent=user_agent,
                user=user,
                reason="mfa_failed",
                error_status=429 if lock_triggered else 401,
                error_code="too_many_attempts" if lock_triggered else "invalid_credentials",
                lock_triggered=lock_triggered,
            )

    if role_name in cfg.mfa_required_role_list and not mfa_enabled:
        audit_service.record_event(
            db,
            "login_failed",
            actor_user_id=user.id,
            target_user_id=user.id,
            username=username,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={"reason": "mfa_enrollment_required"},
        )
        db.commit()
        raise AppError(403, "mfa_enrollment_required")

    # Successful login: reset counters, enforce concurrent session limit.
    user.failed_login_attempts = 0
    user.failed_login_first_at = None
    user.locked_until = None
    user.last_login_at = now
    user.last_login_ip = ip_address

    active_count = session_repo.count_active_for_user(db, user.id)
    if active_count >= cfg.max_sessions_per_user:
        session_repo.remove_oldest_sessions(db, user.id, cfg.max_sessions_per_user - 1)

    refresh_token = generate_refresh_token()
    auth_session = AuthSession(
        session_key=str(uuid.uuid4()),
        user_id=user.id,
        refresh_token_hash=hash_token(refresh_token),
        refresh_expires_at=now + timedelta(days=cfg.refresh_token_days),
        last_used_at=now,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    session_repo.add_session(db, auth_session)
    audit_service.record_event(
        db,
        "login_success",
        actor_user_id=user.id,
        target_user_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"session": auth_session.session_key},
    )
    db.commit()
    db.refresh(user)
    return _issue_tokens(db, user, auth_session, refresh_token, cfg)


def refresh(
    db: Session,
    *,
    refresh_token: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
    settings: Settings | None = None,
) -> TokenResponse:
    cfg = settings or get_settings()
    token_hash = hash_token(refresh_token, cfg)
    legacy_hash = hash_token_legacy(refresh_token)
    auth_session = session_repo.get_by_refresh_hash(db, token_hash)
    if auth_session is None and legacy_hash != token_hash:
        auth_session = session_repo.get_by_refresh_hash(db, legacy_hash)
        if auth_session is not None:
            token_hash = legacy_hash
    if auth_session is None:
        raise AppError(401, "unauthorized")
    now = utcnow()
    if (
        auth_session.revoked_at is not None
        or (ensure_utc(auth_session.refresh_expires_at) or now) <= now
    ):
        raise AppError(401, "unauthorized")
    user = user_repo.get_user(db, auth_session.user_id)
    if user is None or user.status != "active" or not user.role_links:
        raise AppError(401, "unauthorized")
    if not user.role_links[0].role.is_active:
        raise AppError(401, "unauthorized")

    new_refresh_token = generate_refresh_token()
    new_expires_at = now + timedelta(days=cfg.refresh_token_days)
    rotated = session_repo.rotate_refresh_token(
        db,
        session_id=auth_session.id,
        old_hash=token_hash,
        new_hash=hash_token(new_refresh_token),
        new_expires_at=new_expires_at,
        last_used_at=now,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    if not rotated:
        db.rollback()
        raise AppError(401, "unauthorized")
    db.refresh(auth_session)
    audit_service.record_event(
        db,
        "token_refreshed",
        actor_user_id=user.id,
        target_user_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"session": auth_session.session_key},
    )
    db.commit()
    return _issue_tokens(db, user, auth_session, new_refresh_token, cfg)


def logout(
    db: Session,
    *,
    user: User,
    auth_session: AuthSession,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    session_repo.revoke_session(db, auth_session, "logout")
    audit_service.record_event(
        db,
        "logout",
        actor_user_id=user.id,
        target_user_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"session": auth_session.session_key},
    )
    db.commit()

