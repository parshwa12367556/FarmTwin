"""M02 HTTP endpoints: robots, devices, associations, heartbeat and credentials."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header, Query, Request, status
from sqlalchemy.orm import Session

from app.core.cookies import client_ip_from_request, user_agent_from_request
from app.database.session import get_db
from app.permissions.dependencies import AuthContext, require_permission
from app.schemas.common import MessageResponse
from app.schemas.device import (
    AssociationCreateRequest,
    AssociationListResponse,
    AssociationReleaseRequest,
    AssociationReplaceRequest,
    AssociationResponse,
    CurrentPasswordRequest,
    DeviceCreateRequest,
    DeviceCredentialListResponse,
    DeviceCredentialSecretResponse,
    DeviceListResponse,
    DeviceRegistrationResponse,
    DeviceResponse,
    DeviceRevokeCredentialRequest,
    DeviceStatusResponse,
    DeviceStatusUpdateRequest,
    DeviceUpdateRequest,
    HeartbeatHistoryResponse,
    HeartbeatRequest,
    HeartbeatResponse,
)
from app.schemas.robot import (
    RobotCreateRequest,
    RobotListResponse,
    RobotOperationalStatusUpdateRequest,
    RobotResponse,
    RobotStatusUpdateRequest,
    RobotUpdateRequest,
    RobotUserAssignRequest,
    RobotUserListResponse,
    RobotUserRemoveRequest,
    RobotUserResponse,
)
from app.services import device_service, heartbeat_service, robot_service

router = APIRouter()


# ---------------------------------------------------------------------------
# Robots
# ---------------------------------------------------------------------------


@router.post(
    "/robots",
    response_model=RobotResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["M02 Robots"],
)
def create_robot(
    payload: RobotCreateRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permission("devices:manage")),
    db: Session = Depends(get_db),
):
    return robot_service.create_robot(
        db,
        actor=ctx.user,
        name=payload.name,
        model=payload.model,
        description=payload.description,
        operational_status=payload.operational_status,
        current_password=payload.current_password,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )


@router.get("/robots", response_model=RobotListResponse, tags=["M02 Robots"])
def list_robots(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    status_filter: str | None = Query(default=None, alias="status", max_length=20),
    operational_status: str | None = Query(default=None, max_length=20),
    search: str | None = Query(default=None, max_length=100),
    ctx: AuthContext = Depends(require_permission("dashboard:view")),
    db: Session = Depends(get_db),
):
    return robot_service.list_robots(
        db,
        actor=ctx.user,
        limit=limit,
        offset=offset,
        status=status_filter,
        operational_status=operational_status,
        search=search,
    )


@router.get("/robots/{robot_uid}", response_model=RobotResponse, tags=["M02 Robots"])
def get_robot(
    robot_uid: str,
    ctx: AuthContext = Depends(require_permission("dashboard:view")),
    db: Session = Depends(get_db),
):
    return robot_service.get_robot(db, actor=ctx.user, robot_uid=robot_uid)


@router.patch("/robots/{robot_uid}", response_model=RobotResponse, tags=["M02 Robots"])
def update_robot(
    robot_uid: str,
    payload: RobotUpdateRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permission("devices:manage")),
    db: Session = Depends(get_db),
):
    data = payload.model_dump(exclude_unset=True)
    current_password = data.pop("current_password", None)
    return robot_service.update_robot(
        db,
        actor=ctx.user,
        robot_uid=robot_uid,
        data=data,
        current_password=current_password,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )


@router.patch(
    "/robots/{robot_uid}/status",
    response_model=RobotResponse,
    tags=["M02 Robots"],
)
def update_robot_status(
    robot_uid: str,
    payload: RobotStatusUpdateRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permission("devices:manage")),
    db: Session = Depends(get_db),
):
    return robot_service.update_status(
        db,
        actor=ctx.user,
        robot_uid=robot_uid,
        status=payload.status,
        current_password=payload.current_password,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )


@router.patch(
    "/robots/{robot_uid}/operational-status",
    response_model=RobotResponse,
    tags=["M02 Robots"],
)
def update_robot_operational_status(
    robot_uid: str,
    payload: RobotOperationalStatusUpdateRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permission("devices:manage")),
    db: Session = Depends(get_db),
):
    return robot_service.update_operational_status(
        db,
        actor=ctx.user,
        robot_uid=robot_uid,
        operational_status=payload.operational_status,
        current_password=payload.current_password,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )


@router.get(
    "/robots/{robot_uid}/users",
    response_model=RobotUserListResponse,
    tags=["M02 Robots"],
)
def list_robot_users(
    robot_uid: str,
    ctx: AuthContext = Depends(require_permission("devices:manage")),
    db: Session = Depends(get_db),
):
    return robot_service.list_assigned_users(db, actor=ctx.user, robot_uid=robot_uid)


@router.post(
    "/robots/{robot_uid}/users",
    response_model=RobotUserResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["M02 Robots"],
)
def assign_robot_user(
    robot_uid: str,
    payload: RobotUserAssignRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permission("devices:manage")),
    db: Session = Depends(get_db),
):
    return robot_service.assign_user(
        db,
        actor=ctx.user,
        robot_uid=robot_uid,
        user_id=payload.user_id,
        current_password=payload.current_password,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )


@router.delete(
    "/robots/{robot_uid}/users/{user_id}",
    response_model=MessageResponse,
    tags=["M02 Robots"],
)
def remove_robot_user(
    robot_uid: str,
    user_id: int,
    payload: RobotUserRemoveRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permission("devices:manage")),
    db: Session = Depends(get_db),
):
    robot_service.remove_user(
        db,
        actor=ctx.user,
        robot_uid=robot_uid,
        user_id=user_id,
        current_password=payload.current_password,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )
    return MessageResponse(message="User removed from robot")


@router.get(
    "/robots/{robot_uid}/associations",
    response_model=AssociationListResponse,
    tags=["M02 Associations"],
)
def list_robot_associations(
    robot_uid: str,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    ctx: AuthContext = Depends(require_permission("history:view")),
    db: Session = Depends(get_db),
):
    return device_service.list_robot_associations(
        db, actor=ctx.user, robot_uid=robot_uid, limit=limit, offset=offset
    )


# ---------------------------------------------------------------------------
# Devices
# ---------------------------------------------------------------------------


@router.post(
    "/devices",
    response_model=DeviceRegistrationResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["M02 Devices"],
)
def create_device(
    payload: DeviceCreateRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permission("devices:manage")),
    db: Session = Depends(get_db),
):
    return device_service.create_device(
        db,
        actor=ctx.user,
        name=payload.name,
        device_type=payload.device_type,
        description=payload.description,
        firmware_version=payload.firmware_version,
        configuration=payload.configuration,
        robot_uid=payload.robot_uid,
        current_password=payload.current_password,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )


@router.get("/devices", response_model=DeviceListResponse, tags=["M02 Devices"])
def list_devices(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    robot_uid: str | None = Query(default=None, max_length=32),
    status_filter: str | None = Query(default=None, alias="status", max_length=20),
    device_type: str | None = Query(default=None, max_length=20),
    online: bool | None = Query(default=None),
    search: str | None = Query(default=None, max_length=100),
    ctx: AuthContext = Depends(require_permission("dashboard:view")),
    db: Session = Depends(get_db),
):
    return device_service.list_devices(
        db,
        actor=ctx.user,
        limit=limit,
        offset=offset,
        robot_uid=robot_uid,
        status=status_filter,
        device_type=device_type,
        online=online,
        search=search,
    )


@router.get("/devices/{device_id}", response_model=DeviceResponse, tags=["M02 Devices"])
def get_device(
    device_id: str,
    ctx: AuthContext = Depends(require_permission("dashboard:view")),
    db: Session = Depends(get_db),
):
    return device_service.get_device(db, actor=ctx.user, device_id=device_id)


@router.patch("/devices/{device_id}", response_model=DeviceResponse, tags=["M02 Devices"])
def update_device(
    device_id: str,
    payload: DeviceUpdateRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permission("devices:manage")),
    db: Session = Depends(get_db),
):
    data = payload.model_dump(exclude_unset=True)
    current_password = data.pop("current_password", None)
    return device_service.update_device(
        db,
        actor=ctx.user,
        device_id=device_id,
        data=data,
        current_password=current_password,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )


@router.patch(
    "/devices/{device_id}/status",
    response_model=DeviceResponse,
    tags=["M02 Devices"],
)
def update_device_status(
    device_id: str,
    payload: DeviceStatusUpdateRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permission("devices:manage")),
    db: Session = Depends(get_db),
):
    return device_service.update_status(
        db,
        actor=ctx.user,
        device_id=device_id,
        status=payload.status,
        current_password=payload.current_password,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )


@router.get(
    "/devices/{device_id}/status",
    response_model=DeviceStatusResponse,
    tags=["M02 Devices"],
)
def get_device_status(
    device_id: str,
    ctx: AuthContext = Depends(require_permission("dashboard:view")),
    db: Session = Depends(get_db),
):
    return device_service.get_status(db, actor=ctx.user, device_id=device_id)


@router.get(
    "/devices/{device_id}/associations",
    response_model=AssociationListResponse,
    tags=["M02 Associations"],
)
def list_device_associations(
    device_id: str,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    ctx: AuthContext = Depends(require_permission("history:view")),
    db: Session = Depends(get_db),
):
    return device_service.list_device_associations(
        db, actor=ctx.user, device_id=device_id, limit=limit, offset=offset
    )


@router.post(
    "/devices/{device_id}/associate",
    response_model=AssociationResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["M02 Associations"],
)
def associate_device(
    device_id: str,
    payload: AssociationCreateRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permission("devices:manage")),
    db: Session = Depends(get_db),
):
    return device_service.associate_device(
        db,
        actor=ctx.user,
        device_id=device_id,
        robot_uid=payload.robot_uid,
        current_password=payload.current_password,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )


@router.post(
    "/devices/{device_id}/replace",
    response_model=AssociationResponse,
    tags=["M02 Associations"],
)
def replace_device(
    device_id: str,
    payload: AssociationReplaceRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permission("devices:manage")),
    db: Session = Depends(get_db),
):
    return device_service.replace_device(
        db,
        actor=ctx.user,
        old_device_id=device_id,
        new_device_id=payload.new_device_id,
        current_password=payload.current_password,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )


@router.delete(
    "/devices/{device_id}/association",
    response_model=MessageResponse,
    tags=["M02 Associations"],
)
def release_device_association(
    device_id: str,
    payload: AssociationReleaseRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permission("devices:manage")),
    db: Session = Depends(get_db),
):
    device_service.release_device_association(
        db,
        actor=ctx.user,
        device_id=device_id,
        current_password=payload.current_password,
        reason=payload.reason,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )
    return MessageResponse(message="Device association released")


# ---------------------------------------------------------------------------
# Device credentials
# ---------------------------------------------------------------------------


@router.get(
    "/devices/{device_id}/credentials",
    response_model=DeviceCredentialListResponse,
    tags=["M02 Credentials"],
)
def list_device_credentials(
    device_id: str,
    ctx: AuthContext = Depends(require_permission("devices:manage")),
    db: Session = Depends(get_db),
):
    return device_service.list_credentials(db, actor=ctx.user, device_id=device_id)


@router.post(
    "/devices/{device_id}/credentials/rotate",
    response_model=DeviceCredentialSecretResponse,
    tags=["M02 Credentials"],
)
def rotate_device_credential(
    device_id: str,
    payload: CurrentPasswordRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permission("devices:manage")),
    db: Session = Depends(get_db),
):
    return device_service.rotate_credential(
        db,
        actor=ctx.user,
        device_id=device_id,
        current_password=payload.current_password,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )


@router.post(
    "/devices/{device_id}/credentials/revoke",
    response_model=MessageResponse,
    tags=["M02 Credentials"],
)
def revoke_device_credential(
    device_id: str,
    payload: DeviceRevokeCredentialRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permission("devices:manage")),
    db: Session = Depends(get_db),
):
    count = device_service.revoke_credential(
        db,
        actor=ctx.user,
        device_id=device_id,
        current_password=payload.current_password,
        reason=payload.reason,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )
    return MessageResponse(message=f"Revoked {count} active credential(s)")


# ---------------------------------------------------------------------------
# Device authentication heartbeat
# ---------------------------------------------------------------------------


@router.post(
    "/devices/{device_id}/heartbeat",
    response_model=HeartbeatResponse,
    tags=["M02 Heartbeat"],
)
def device_heartbeat(
    device_id: str,
    payload: HeartbeatRequest,
    request: Request,
    x_device_id: str | None = Header(default=None, alias="X-Device-Id"),
    x_device_secret: str | None = Header(default=None, alias="X-Device-Secret"),
    db: Session = Depends(get_db),
):
    return heartbeat_service.process_heartbeat(
        db,
        device_id=device_id,
        header_device_id=x_device_id,
        device_secret=x_device_secret,
        message_id=payload.message_id,
        device_timestamp=payload.device_timestamp,
        firmware_version=payload.firmware_version,
        source_ip=client_ip_from_request(request),
    )


@router.get(
    "/devices/{device_id}/heartbeats",
    response_model=HeartbeatHistoryResponse,
    tags=["M02 Heartbeat"],
)
def list_device_heartbeats(
    device_id: str,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    ctx: AuthContext = Depends(require_permission("history:view")),
    db: Session = Depends(get_db),
):
    return heartbeat_service.list_heartbeats(
        db,
        actor=ctx.user,
        device_id=device_id,
        limit=limit,
        offset=offset,
    )
