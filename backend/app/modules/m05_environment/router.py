"""M05 HTTP endpoints: environmental telemetry ingest, readings, thresholds."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, Path, Query, Request
from sqlalchemy.orm import Session

from app.core.cookies import client_ip_from_request, user_agent_from_request
from app.core.exceptions import validation_error
from app.core.rate_limit import enforce_environment_read_rate_limit
from app.database.session import get_db
from app.permissions.dependencies import AuthContext, require_permission
from app.schemas.environment import (
    DeviceEnvironmentThresholdResponse,
    EnvironmentHistoryResponse,
    EnvironmentLatestResponse,
    EnvironmentTelemetryRequest,
    EnvironmentTelemetryResponse,
    EnvironmentThresholdUpdateRequest,
)
from app.services import environment_service

router = APIRouter()


def environment_read_access(
    ctx: AuthContext = Depends(require_permission("dashboard:view")),
) -> AuthContext:
    """Check the M01 permission and apply the per-user environment limit."""
    enforce_environment_read_rate_limit(ctx.user.id)
    return ctx


def environment_history_access(
    ctx: AuthContext = Depends(require_permission("history:view")),
) -> AuthContext:
    """History access has its own permission and the shared read limit."""
    enforce_environment_read_rate_limit(ctx.user.id)
    return ctx


@router.post(
    "/devices/{device_id}/environment-telemetry",
    response_model=EnvironmentTelemetryResponse,
    tags=["M05 Environment"],
)
def ingest_environment_telemetry(
    payload: EnvironmentTelemetryRequest,
    request: Request,
    device_id: str = Path(min_length=1, max_length=32),
    x_device_id: str | None = Header(default=None, alias="X-Device-Id"),
    x_device_secret: str | None = Header(default=None, alias="X-Device-Secret"),
    db: Session = Depends(get_db),
):
    return environment_service.process_environment_telemetry(
        db,
        device_id=device_id,
        header_device_id=x_device_id,
        device_secret=x_device_secret,
        schema_version=payload.schema_version,
        message_id=payload.msg_id,
        device_timestamp=payload.ts,
        source=payload.source,
        temperature_c=payload.temperature_c,
        humidity_percent=payload.humidity_percent,
        rain_status=payload.rain_status,
        source_ip=client_ip_from_request(request),
    )


@router.get(
    "/environment/latest",
    response_model=EnvironmentLatestResponse,
    tags=["M05 Environment"],
)
def get_latest_environment_readings(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    ctx: AuthContext = Depends(environment_read_access),
    db: Session = Depends(get_db),
):
    return environment_service.list_latest_readings(
        db, actor=ctx.user, limit=limit, offset=offset
    )


@router.get(
    "/devices/{device_id}/environment/readings",
    response_model=EnvironmentHistoryResponse,
    tags=["M05 Environment"],
)
def get_device_environment_readings(
    device_id: str = Path(min_length=1, max_length=32),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    recorded_from: str | None = Query(default=None, alias="from", max_length=40),
    recorded_to: str | None = Query(default=None, alias="to", max_length=40),
    ctx: AuthContext = Depends(environment_history_access),
    db: Session = Depends(get_db),
):
    def _parse(value: str | None, name: str):
        if value is None:
            return None
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise validation_error(name, "Invalid ISO 8601 timestamp") from exc
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed

    return environment_service.get_device_history(
        db,
        actor=ctx.user,
        device_id=device_id,
        recorded_from=_parse(recorded_from, "from"),
        recorded_to=_parse(recorded_to, "to"),
        limit=limit,
        offset=offset,
    )


@router.get(
    "/devices/{device_id}/environment/thresholds",
    response_model=DeviceEnvironmentThresholdResponse,
    tags=["M05 Environment"],
)
def get_device_environment_thresholds(
    device_id: str = Path(min_length=1, max_length=32),
    ctx: AuthContext = Depends(environment_read_access),
    db: Session = Depends(get_db),
):
    return environment_service.get_device_thresholds(
        db, actor=ctx.user, device_id=device_id
    )


@router.put(
    "/devices/{device_id}/environment/thresholds",
    response_model=DeviceEnvironmentThresholdResponse,
    tags=["M05 Environment"],
)
def update_device_environment_thresholds(
    payload: EnvironmentThresholdUpdateRequest,
    request: Request,
    device_id: str = Path(min_length=1, max_length=32),
    ctx: AuthContext = Depends(require_permission("settings:manage")),
    db: Session = Depends(get_db),
):
    data = payload.model_dump(exclude_unset=True)
    current_password = data.pop("current_password", None)
    return environment_service.update_device_thresholds(
        db,
        actor=ctx.user,
        device_id=device_id,
        data=data,
        current_password=current_password,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )
