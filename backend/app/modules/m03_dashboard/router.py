"""M03 HTTP endpoints: read-only Main Dashboard overview APIs."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.rate_limit import enforce_dashboard_rate_limit
from app.database.session import get_db
from app.permissions.dependencies import AuthContext, require_permission
from app.schemas.dashboard import (
    AlertsOverviewResponse,
    DashboardSummaryResponse,
    DeviceOverviewResponse,
    EnvironmentOverviewResponse,
    FarmOverviewResponse,
    IrrigationOverviewResponse,
    LocationOverviewResponse,
    PowerOverviewResponse,
    RecentActivitiesResponse,
    RobotOverviewResponse,
    SoilOverviewResponse,
    WaterOverviewResponse,
)
from app.services import dashboard_service

router = APIRouter()


def dashboard_access(
    ctx: AuthContext = Depends(require_permission("dashboard:view")),
) -> AuthContext:
    """Check the M01 permission and apply the per-user dashboard rate limit."""
    enforce_dashboard_rate_limit(ctx.user.id)
    return ctx


@router.get(
    "/dashboard/summary",
    response_model=DashboardSummaryResponse,
    tags=["M03 Dashboard"],
)
def get_summary(
    ctx: AuthContext = Depends(dashboard_access),
    db: Session = Depends(get_db),
):
    return dashboard_service.get_summary(db, ctx=ctx)


@router.get(
    "/dashboard/farm-overview",
    response_model=FarmOverviewResponse,
    tags=["M03 Dashboard"],
)
def get_farm_overview(
    ctx: AuthContext = Depends(dashboard_access),
    db: Session = Depends(get_db),
):
    return dashboard_service.get_farm_overview(db, ctx=ctx)


@router.get(
    "/dashboard/robot-overview",
    response_model=RobotOverviewResponse,
    tags=["M03 Dashboard"],
)
def get_robot_overview(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    status_filter: str | None = Query(default=None, alias="status", max_length=20),
    operational_status: str | None = Query(default=None, max_length=20),
    search: str | None = Query(default=None, max_length=100),
    ctx: AuthContext = Depends(dashboard_access),
    db: Session = Depends(get_db),
):
    return dashboard_service.list_robot_overview(
        db,
        ctx=ctx,
        limit=limit,
        offset=offset,
        status=status_filter,
        operational_status=operational_status,
        search=search,
    )


@router.get(
    "/dashboard/device-overview",
    response_model=DeviceOverviewResponse,
    tags=["M03 Dashboard"],
)
def get_device_overview(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    status_filter: str | None = Query(default=None, alias="status", max_length=20),
    device_type: str | None = Query(default=None, max_length=20),
    online: bool | None = Query(default=None),
    search: str | None = Query(default=None, max_length=100),
    ctx: AuthContext = Depends(dashboard_access),
    db: Session = Depends(get_db),
):
    return dashboard_service.list_device_overview(
        db,
        ctx=ctx,
        limit=limit,
        offset=offset,
        status=status_filter,
        device_type=device_type,
        online=online,
        search=search,
    )


@router.get(
    "/dashboard/soil-overview",
    response_model=SoilOverviewResponse,
    tags=["M03 Dashboard"],
)
def get_soil_overview(
    ctx: AuthContext = Depends(dashboard_access),
    db: Session = Depends(get_db),
):
    return dashboard_service.get_soil_overview(db, ctx=ctx)


@router.get(
    "/dashboard/environment-overview",
    response_model=EnvironmentOverviewResponse,
    tags=["M03 Dashboard"],
)
def get_environment_overview(
    ctx: AuthContext = Depends(dashboard_access),
    db: Session = Depends(get_db),
):
    return dashboard_service.get_environment_overview(db, ctx=ctx)


@router.get(
    "/dashboard/irrigation-overview",
    response_model=IrrigationOverviewResponse,
    tags=["M03 Dashboard"],
)
def get_irrigation_overview(
    ctx: AuthContext = Depends(dashboard_access),
    db: Session = Depends(get_db),
):
    return dashboard_service.get_irrigation_overview(db, ctx=ctx)


@router.get(
    "/dashboard/water-overview",
    response_model=WaterOverviewResponse,
    tags=["M03 Dashboard"],
)
def get_water_overview(
    ctx: AuthContext = Depends(dashboard_access),
    db: Session = Depends(get_db),
):
    return dashboard_service.get_water_overview(db, ctx=ctx)


@router.get(
    "/dashboard/power-overview",
    response_model=PowerOverviewResponse,
    tags=["M03 Dashboard"],
)
def get_power_overview(
    ctx: AuthContext = Depends(dashboard_access),
    db: Session = Depends(get_db),
):
    return dashboard_service.get_power_overview(db, ctx=ctx)


@router.get(
    "/dashboard/location-overview",
    response_model=LocationOverviewResponse,
    tags=["M03 Dashboard"],
)
def get_location_overview(
    ctx: AuthContext = Depends(dashboard_access),
    db: Session = Depends(get_db),
):
    return dashboard_service.get_location_overview(db, ctx=ctx)


@router.get(
    "/dashboard/alerts-overview",
    response_model=AlertsOverviewResponse,
    tags=["M03 Dashboard"],
)
def get_alerts_overview(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    severity: str | None = Query(default=None, max_length=20),
    status_filter: str | None = Query(default=None, alias="status", max_length=20),
    ctx: AuthContext = Depends(dashboard_access),
    db: Session = Depends(get_db),
):
    return dashboard_service.get_alerts_overview(
        db,
        ctx=ctx,
        limit=limit,
        offset=offset,
        severity=severity,
        status=status_filter,
    )


@router.get(
    "/dashboard/recent-activities",
    response_model=RecentActivitiesResponse,
    tags=["M03 Dashboard"],
)
def get_recent_activities(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    event_type: str | None = Query(default=None, max_length=64),
    category: str | None = Query(default=None, max_length=20),
    ctx: AuthContext = Depends(dashboard_access),
    db: Session = Depends(get_db),
):
    return dashboard_service.list_recent_activities(
        db,
        ctx=ctx,
        limit=limit,
        offset=offset,
        event_type=event_type,
        category=category,
    )
