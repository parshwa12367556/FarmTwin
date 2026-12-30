"""Shared pytest fixtures for M01 tests. Uses isolated temporary SQLite files."""

from __future__ import annotations

import os

os.environ["FT_ENVIRONMENT"] = "test"
os.environ["FT_SECRET_KEY"] = "unit-test-secret-key-0123456789abcdef0123456789"
os.environ["FT_DATABASE_URL"] = "sqlite:///./test_placeholder.db"
os.environ["FT_EXPOSE_RESET_TOKEN"] = "true"
os.environ["FT_ALLOW_CUSTOM_ROLES"] = "false"
os.environ["FT_MAX_FAILED_LOGINS"] = "3"
os.environ["FT_FAILURE_WINDOW_MINUTES"] = "15"
os.environ["FT_LOCKOUT_MINUTES"] = "5"
os.environ["FT_LOGIN_RATE_LIMIT_PER_MINUTE"] = "10"
os.environ["FT_PASSWORD_MIN_LENGTH"] = "12"
os.environ["FT_PASSWORD_HISTORY_COUNT"] = "3"
os.environ["FT_ACCESS_TOKEN_MINUTES"] = "30"
os.environ["FT_REFRESH_TOKEN_DAYS"] = "7"
os.environ["FT_MFA_REQUIRED_ROLES"] = ""
os.environ["FT_CORS_ORIGINS"] = "http://localhost:3000"
os.environ["FT_TRUSTED_HOSTS"] = "localhost,127.0.0.1,testserver"
os.environ["FT_HEARTBEAT_TIMEOUT_SECONDS"] = "15"
os.environ["FT_HEARTBEAT_MAX_CLOCK_SKEW_SECONDS"] = "300"
os.environ["FT_HEARTBEAT_RATE_LIMIT_PER_MINUTE"] = "60"
os.environ["FT_DEVICE_AUTH_RATE_LIMIT_PER_MINUTE"] = "60"
os.environ["FT_DEVICE_CONFIG_MAX_BYTES"] = "4096"
os.environ["FT_DASHBOARD_RATE_LIMIT_PER_MINUTE"] = "120"
os.environ["FT_SOIL_STALE_TIMEOUT_SECONDS"] = "30"
os.environ["FT_SOIL_INGEST_RATE_LIMIT_PER_MINUTE"] = "120"
os.environ["FT_SOIL_RATE_LIMIT_PER_MINUTE"] = "120"
os.environ["FT_SOIL_TELEMETRY_MAX_REQUEST_BODY_BYTES"] = "4096"
os.environ["FT_ENVIRONMENT_STALE_TIMEOUT_SECONDS"] = "30"
os.environ["FT_ENVIRONMENT_INGEST_RATE_LIMIT_PER_MINUTE"] = "120"
os.environ["FT_ENVIRONMENT_RATE_LIMIT_PER_MINUTE"] = "120"
os.environ["FT_ENVIRONMENT_TELEMETRY_MAX_REQUEST_BODY_BYTES"] = "4096"
os.environ["FT_MOVEMENT_COMMAND_EXPIRY_SECONDS"] = "30"
os.environ["FT_MOVEMENT_COMMAND_TIMEOUT_SECONDS"] = "10"
os.environ["FT_MOVEMENT_MIN_SPEED_PERCENT"] = "1"
os.environ["FT_MOVEMENT_MAX_SPEED_PERCENT"] = "100"
os.environ["FT_MOVEMENT_MAX_DURATION_SECONDS"] = "300"
os.environ["FT_MOVEMENT_RATE_LIMIT_PER_MINUTE"] = "120"
os.environ["FT_MOVEMENT_INGEST_RATE_LIMIT_PER_MINUTE"] = "120"
os.environ["FT_MOVEMENT_DEVICE_RATE_LIMIT_PER_MINUTE"] = "120"
os.environ["FT_MOVEMENT_READ_RATE_LIMIT_PER_MINUTE"] = "120"
os.environ["FT_MOVEMENT_USER_RATE_LIMIT_PER_MINUTE"] = "120"
os.environ["FT_MOVEMENT_ROBOT_RATE_LIMIT_PER_MINUTE"] = "120"
os.environ["FT_LOCATION_STALE_TIMEOUT_SECONDS"] = "300"
os.environ["FT_LOCATION_INGEST_RATE_LIMIT_PER_MINUTE"] = "120"
os.environ["FT_LOCATION_RATE_LIMIT_PER_MINUTE"] = "120"
os.environ["FT_LOCATION_TELEMETRY_MAX_REQUEST_BODY_BYTES"] = "4096"
os.environ["FT_DIGITAL_TWIN_RATE_LIMIT_PER_MINUTE"] = "120"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.core.location_events import reset_events as reset_location_events
from app.core.rate_limit import (
    dashboard_rate_limiter,
    device_auth_rate_limiter,
    device_heartbeat_rate_limiter,
    digital_twin_read_rate_limiter,
    environment_ingest_rate_limiter,
    environment_read_rate_limiter,
    location_ingest_rate_limiter,
    location_read_rate_limiter,
    movement_device_rate_limiter,
    movement_read_rate_limiter,
    movement_robot_rate_limiter,
    movement_user_rate_limiter,
    login_rate_limiter,
    soil_ingest_rate_limiter,
    soil_read_rate_limiter,
)
from app.core.security import hash_password
from app.database.base import Base
from app.database.session import get_db, make_engine
from app.main import app
from app.models.user import User
from app.repositories import role_repo
from app.services.bootstrap_service import seed_roles_and_permissions
from app.services.soil_service import ensure_crop_profiles

PASSWORD = "StrongPass!2026"


@pytest.fixture()
def db_factory(tmp_path):
    # Set FT_TEST_DATABASE_URL to a PostgreSQL URL to run the entire regression
    # suite on PostgreSQL, with one isolated schema per test.
    pg_test_url = os.environ.get("FT_TEST_DATABASE_URL", "")
    if pg_test_url.startswith("postgresql"):
        import uuid

        import sqlalchemy as sa

        schema = "ft_test_" + uuid.uuid4().hex[:12]
        admin_engine = make_engine(pg_test_url)
        with admin_engine.begin() as conn:
            conn.execute(sa.text(f'CREATE SCHEMA "{schema}"'))
        engine = make_engine(pg_test_url, schema=schema)
    else:
        schema = None
        db_path = (tmp_path / "m01_test.db").as_posix()
        engine = make_engine(f"sqlite:///{db_path}")
    if schema:
        # Qualify DDL with the isolated schema; leaving it unqualified would let
        # SQLAlchemy see seeded tables in public and skip creation altogether.
        tables = list(Base.metadata.tables.values())
        for table in tables:
            table.schema = schema
        try:
            Base.metadata.create_all(engine)
        finally:
            for table in tables:
                table.schema = None
    else:
        Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with factory() as db:
        seed_roles_and_permissions(db)
        ensure_crop_profiles(db)
        db.commit()
    try:
        yield factory
    finally:
        engine.dispose()
        if pg_test_url.startswith("postgresql"):
            with admin_engine.begin() as conn:
                conn.execute(sa.text(f'DROP SCHEMA "{schema}" CASCADE'))
            admin_engine.dispose()


@pytest.fixture()
def db(db_factory):
    session = db_factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def seed_users(db_factory):
    with db_factory() as session:
        users = {}
        for username, role_name in (
            ("adminuser", "administrator"),
            ("operatoruser", "operator"),
            ("vieweruser", "viewer"),
        ):
            role = role_repo.get_role_by_name(session, role_name)
            user = User(
                username=username,
                email=f"{username}@example.test",
                full_name=f"{role_name.title()} User",
                password_hash=hash_password(PASSWORD),
                status="active",
            )
            session.add(user)
            session.flush()
            role_repo.assign_user_role(session, user.id, role)
            users[role_name] = {"id": user.id, "username": username}
        session.commit()
    return users


@pytest.fixture()
def client(db_factory):
    def override_get_db():
        session = db_factory()
        try:
            yield session
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    login_rate_limiter.reset()
    device_heartbeat_rate_limiter.reset()
    device_auth_rate_limiter.reset()
    dashboard_rate_limiter.reset()
    soil_ingest_rate_limiter.reset()
    soil_read_rate_limiter.reset()
    environment_ingest_rate_limiter.reset()
    environment_read_rate_limiter.reset()
    movement_device_rate_limiter.reset()
    movement_read_rate_limiter.reset()
    movement_robot_rate_limiter.reset()
    movement_user_rate_limiter.reset()
    location_ingest_rate_limiter.reset()
    location_read_rate_limiter.reset()
    digital_twin_read_rate_limiter.reset()
    reset_location_events()
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    login_rate_limiter.reset()
    device_heartbeat_rate_limiter.reset()
    device_auth_rate_limiter.reset()
    dashboard_rate_limiter.reset()
    soil_ingest_rate_limiter.reset()
    soil_read_rate_limiter.reset()
    environment_ingest_rate_limiter.reset()
    environment_read_rate_limiter.reset()
    movement_device_rate_limiter.reset()
    movement_read_rate_limiter.reset()
    movement_robot_rate_limiter.reset()
    movement_user_rate_limiter.reset()
    location_ingest_rate_limiter.reset()
    location_read_rate_limiter.reset()
    digital_twin_read_rate_limiter.reset()
    reset_location_events()


def login(client: TestClient, username: str, password: str = PASSWORD, mfa_code: str | None = None):
    payload = {"username": username, "password": password}
    if mfa_code is not None:
        payload["mfa_code"] = mfa_code
    return client.post("/api/v1/auth/login", json=payload)


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
