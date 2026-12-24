"""M04 HTTP endpoints: soil telemetry ingest, readings, calibration and thresholds."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header, Path, Query, Request
from sqlalchemy.orm import Session

from app.core.cookies import client_ip_from_request, user_agent_from_request
from app.core.rate_limit import enforce_soil_read_rate_limit
from app.database.session import get_db
from app.permissions.dependencies import AuthContext, require_permission
from app.schemas.soil import (
    CropSoilProfileListResponse,
    CropSoilProfileResponse,
    DeviceSoilThresholdResponse,
    SoilCalibrationRequest,
    SoilCalibrationResponse,
    SoilHistoryResponse,
    SoilLatestResponse,
    SoilTelemetryRequest,
    SoilTelemetryResponse,
    SoilThresholdUpdateRequest,
)
from app.services import soil_service

router = APIRouter()


def soil_read_access(
    ctx: AuthContext = Depends(require_permission("dashboard:view")),
) -> AuthContext:
    """Check the M01 permission and apply the per-user soil read rate limit."""
    enforce_soil_read_rate_limit(ctx.user.id)
    return ctx


def soil_history_access(
    ctx: AuthContext = Depends(require_permission("history:view")),
) -> AuthContext:
    """History access has its own permission and the shared soil read limit."""
    enforce_soil_read_rate_limit(ctx.user.id)
    return ctx


# ---------------------------------------------------------------------------
# Device telemetry ingest (device credential authentication)
# ---------------------------------------------------------------------------


@router.post(
    "/devices/{device_id}/soil-telemetry",
    response_model=SoilTelemetryResponse,
    tags=["M04 Soil"],
)
def ingest_soil_telemetry(
    payload: SoilTelemetryRequest,
    request: Request,
    device_id: str = Path(min_length=1, max_length=32),
    x_device_id: str | None = Header(default=None, alias="X-Device-Id"),
    x_device_secret: str | None = Header(default=None, alias="X-Device-Secret"),
    db: Session = Depends(get_db),
):
    return soil_service.process_soil_telemetry(
        db,
        device_id=device_id,
        header_device_id=x_device_id,
        device_secret=x_device_secret,
        schema_version=payload.schema_version,
        message_id=payload.msg_id,
        device_timestamp=payload.ts,
        source=payload.source,
        soil_moisture_percent=payload.soil_moisture_percent,
        soil_ph=payload.soil_ph,
        source_ip=client_ip_from_request(request),
    )


# ---------------------------------------------------------------------------
# Authenticated reads
# ---------------------------------------------------------------------------


@router.get(
    "/soil/latest",
    response_model=SoilLatestResponse,
    tags=["M04 Soil"],
)
def get_latest_soil_readings(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    ctx: AuthContext = Depends(soil_read_access),
    db: Session = Depends(get_db),
):
    return soil_service.list_latest_readings(
        db, actor=ctx.user, limit=limit, offset=offset
    )


@router.get(
    "/devices/{device_id}/soil/readings",
    response_model=SoilHistoryResponse,
    tags=["M04 Soil"],
)
def get_device_soil_readings(
    device_id: str = Path(min_length=1, max_length=32),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    recorded_from: str | None = Query(default=None, alias="from", max_length=40),
    recorded_to: str | None = Query(default=None, alias="to", max_length=40),
    ctx: AuthContext = Depends(soil_history_access),
    db: Session = Depends(get_db),
):
    from datetime import datetime, timezone

    def _parse(value: str | None, name: str):
        if value is None:
            return None
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            from app.core.exceptions import validation_error

            raise validation_error(name, "Invalid ISO 8601 timestamp") from exc
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed

    return soil_service.get_device_history(
        db,
        actor=ctx.user,
        device_id=device_id,
        recorded_from=_parse(recorded_from, "from"),
        recorded_to=_parse(recorded_to, "to"),
        limit=limit,
        offset=offset,
    )


# ---------------------------------------------------------------------------
# Calibration and thresholds
# ---------------------------------------------------------------------------


@router.get(
    "/devices/{device_id}/soil/calibration",
    response_model=SoilCalibrationResponse,
    tags=["M04 Soil"],
)
def get_soil_calibration(
    device_id: str = Path(min_length=1, max_length=32),
    ctx: AuthContext = Depends(soil_read_access),
    db: Session = Depends(get_db),
):
    return soil_service.get_device_calibration(db, actor=ctx.user, device_id=device_id)


@router.post(
    "/devices/{device_id}/soil/calibration",
    response_model=SoilCalibrationResponse,
    tags=["M04 Soil"],
)
def configure_soil_calibration(
    payload: SoilCalibrationRequest,
    request: Request,
    device_id: str = Path(min_length=1, max_length=32),
    ctx: AuthContext = Depends(require_permission("settings:manage")),
    db: Session = Depends(get_db),
):
    return soil_service.configure_calibration(
        db,
        actor=ctx.user,
        device_id=device_id,
        moisture_slope=payload.moisture_slope,
        moisture_offset=payload.moisture_offset,
        ph_slope=payload.ph_slope,
        ph_offset=payload.ph_offset,
        calibrated_at=payload.calibrated_at,
        current_password=payload.current_password,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )


@router.get(
    "/devices/{device_id}/soil/thresholds",
    response_model=DeviceSoilThresholdResponse,
    tags=["M04 Soil"],
)
def get_device_soil_thresholds(
    device_id: str = Path(min_length=1, max_length=32),
    ctx: AuthContext = Depends(soil_read_access),
    db: Session = Depends(get_db),
):
    return soil_service.get_device_thresholds(
        db, actor=ctx.user, device_id=device_id
    )


@router.put(
    "/devices/{device_id}/soil/thresholds",
    response_model=DeviceSoilThresholdResponse,
    tags=["M04 Soil"],
)
def update_device_soil_thresholds(
    payload: SoilThresholdUpdateRequest,
    request: Request,
    device_id: str = Path(min_length=1, max_length=32),
    ctx: AuthContext = Depends(require_permission("settings:manage")),
    db: Session = Depends(get_db),
):
    data = payload.model_dump(exclude_unset=True)
    current_password = data.pop("current_password", None)
    return soil_service.update_device_thresholds(
        db,
        actor=ctx.user,
        device_id=device_id,
        data=data,
        current_password=current_password,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )


@router.get(
    "/soil/crop-profiles",
    response_model=CropSoilProfileListResponse,
    tags=["M04 Soil"],
)
def list_soil_crop_profiles(
    ctx: AuthContext = Depends(soil_read_access),
    db: Session = Depends(get_db),
):
    return soil_service.list_crop_profiles(db)


@router.put(
    "/soil/crop-profiles/{crop_code}/thresholds",
    response_model=CropSoilProfileResponse,
    tags=["M04 Soil"],
)
def update_crop_soil_thresholds(
    payload: SoilThresholdUpdateRequest,
    request: Request,
    crop_code: str = Path(min_length=1, max_length=16),
    ctx: AuthContext = Depends(require_permission("settings:manage")),
    db: Session = Depends(get_db),
):
    data = payload.model_dump(exclude_unset=True)
    current_password = data.pop("current_password", None)
    return soil_service.update_crop_thresholds(
        db,
        actor=ctx.user,
        crop_code=crop_code,
        data=data,
        current_password=current_password,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )
