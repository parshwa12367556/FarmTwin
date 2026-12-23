"""Robot management service (M02.A / M02.C)."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.device_security import generate_robot_uid
from app.core.exceptions import AppError, validation_error
from app.database.base import utcnow
from app.models.robot import (
    ROBOT_OPERATIONAL_STATUSES,
    ROBOT_STATUSES,
    Robot,
    RobotUserAssignment,
)
from app.models.user import User
from app.repositories import device_repo, robot_repo, user_repo
from app.services import audit_service
from app.services.reauthentication import (
    require_administrator,
    require_current_password,
)
from app.schemas.robot import (
    RobotListResponse,
    RobotResponse,
    RobotUserListResponse,
    RobotUserResponse,
)


def is_admin(actor: User) -> bool:
    return actor.primary_role_name == "administrator"


def accessible_robot_ids(db: Session, actor: User) -> set[int] | None:
    """Return None for administrators (all robots), else the assigned robot IDs."""
    if is_admin(actor):
        return None
    return robot_repo.list_allowed_robot_ids(db, actor.id)


def require_admin_with_reauth(actor: User, current_password: str | None) -> None:
    require_administrator(actor)
    require_current_password(actor, current_password)


def _clean_optional(value: str | None, max_length: int) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if len(cleaned) > max_length:
        raise validation_error("value", f"Value must be at most {max_length} characters")
    return cleaned or None


def _clean_name(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise validation_error("name", "Name must not be blank")
    return cleaned


def _unique_robot_uid(db: Session) -> str:
    for _ in range(5):
        candidate = generate_robot_uid()
        if not robot_repo.robot_uid_exists(db, candidate):
            return candidate
    raise AppError(500, "internal_error")


def to_robot_response(robot: Robot) -> RobotResponse:
    return RobotResponse(
        robot_uid=robot.robot_uid,
        name=robot.name,
        model=robot.model,
        description=robot.description,
        status=robot.status,
        operational_status=robot.operational_status,
        created_at=robot.created_at,
        updated_at=robot.updated_at,
    )


def _get_accessible_robot(db: Session, actor: User, robot_uid: str) -> Robot:
    robot = robot_repo.get_robot_by_uid(db, robot_uid)
    if robot is None:
        raise AppError(404, "not_found")
    allowed = accessible_robot_ids(db, actor)
    if allowed is not None and robot.id not in allowed:
        raise AppError(404, "not_found")
    return robot


def create_robot(
    db: Session,
    *,
    actor: User,
    name: str,
    model: str | None,
    description: str | None,
    operational_status: str,
    current_password: str | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> RobotResponse:
    require_admin_with_reauth(actor, current_password)
    if operational_status not in ROBOT_OPERATIONAL_STATUSES:
        raise validation_error("operational_status", "Invalid operational status")
    robot = Robot(
        robot_uid=_unique_robot_uid(db),
        name=_clean_name(name),
        model=_clean_optional(model, 100),
        description=_clean_optional(description, 500),
        status="active",
        operational_status=operational_status,
        created_by_user_id=actor.id,
    )
    robot_repo.add_robot(db, robot)
    audit_service.record_event(
        db,
        "robot_registered",
        actor_user_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={
            "robot_uid": robot.robot_uid,
            "operational_status": robot.operational_status,
        },
    )
    db.commit()
    db.refresh(robot)
    return to_robot_response(robot)


def list_robots(
    db: Session,
    *,
    actor: User,
    limit: int,
    offset: int,
    status: str | None = None,
    operational_status: str | None = None,
    search: str | None = None,
) -> RobotListResponse:
    if status is not None and status not in ROBOT_STATUSES:
        raise validation_error("status", "Invalid status")
    if (
        operational_status is not None
        and operational_status not in ROBOT_OPERATIONAL_STATUSES
    ):
        raise validation_error("operational_status", "Invalid operational status")
    allowed = accessible_robot_ids(db, actor)
    items, total = robot_repo.list_robots(
        db,
        limit=limit,
        offset=offset,
        status=status,
        operational_status=operational_status,
        search=search.strip() if search else None,
        allowed_robot_ids=allowed,
    )
    return RobotListResponse(
        items=[to_robot_response(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


def get_robot(db: Session, *, actor: User, robot_uid: str) -> RobotResponse:
    return to_robot_response(_get_accessible_robot(db, actor, robot_uid))


def update_robot(
    db: Session,
    *,
    actor: User,
    robot_uid: str,
    data: dict,
    current_password: str | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> RobotResponse:
    require_admin_with_reauth(actor, current_password)
    robot = robot_repo.get_robot_by_uid(db, robot_uid)
    if robot is None:
        raise AppError(404, "not_found")
    changed: dict[str, list] = {}
    if "name" in data:
        if data["name"] is None:
            raise validation_error("name", "Name must not be blank")
        new_name = _clean_name(data["name"])
        if robot.name != new_name:
            changed["name"] = [robot.name, new_name]
            robot.name = new_name
    if "model" in data:
        new_model = _clean_optional(data["model"], 100)
        if robot.model != new_model:
            changed["model"] = [robot.model, new_model]
            robot.model = new_model
    if "description" in data:
        new_description = _clean_optional(data["description"], 500)
        if robot.description != new_description:
            changed["description"] = [robot.description, new_description]
            robot.description = new_description
    if changed:
        audit_service.record_event(
            db,
            "robot_updated",
            actor_user_id=actor.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={
                "robot_uid": robot.robot_uid,
                "changed_fields": sorted(changed.keys()),
            },
        )
        db.commit()
        db.refresh(robot)
    return to_robot_response(robot)


def update_status(
    db: Session,
    *,
    actor: User,
    robot_uid: str,
    status: str,
    current_password: str | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> RobotResponse:
    require_admin_with_reauth(actor, current_password)
    if status not in ROBOT_STATUSES:
        raise validation_error("status", "Invalid status")
    robot = robot_repo.get_robot_by_uid(db, robot_uid)
    if robot is None:
        raise AppError(404, "not_found")
    old_status = robot.status
    if old_status == status:
        return to_robot_response(robot)
    now = utcnow()
    released: list = []
    if status == "inactive":
        released = device_repo.release_active_associations_for_robot(
            db, robot.id, reason="robot_inactive", now=now
        )
    robot.status = status
    audit_service.record_event(
        db,
        "robot_status_changed",
        actor_user_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={
            "robot_uid": robot.robot_uid,
            "old_status": old_status,
            "new_status": status,
            "released_associations": len(released),
        },
    )
    for association in released:
        audit_service.record_event(
            db,
            "device_association_released",
            actor_user_id=actor.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={
                "device_id": association.device.device_id,
                "robot_uid": robot.robot_uid,
                "reason": "robot_inactive",
            },
        )
    db.commit()
    db.refresh(robot)
    return to_robot_response(robot)


def update_operational_status(
    db: Session,
    *,
    actor: User,
    robot_uid: str,
    operational_status: str,
    current_password: str | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> RobotResponse:
    require_admin_with_reauth(actor, current_password)
    if operational_status not in ROBOT_OPERATIONAL_STATUSES:
        raise validation_error("operational_status", "Invalid operational status")
    robot = robot_repo.get_robot_by_uid(db, robot_uid)
    if robot is None:
        raise AppError(404, "not_found")
    old_status = robot.operational_status
    if old_status != operational_status:
        robot.operational_status = operational_status
        audit_service.record_event(
            db,
            "robot_operational_status_changed",
            actor_user_id=actor.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={
                "robot_uid": robot.robot_uid,
                "old_operational_status": old_status,
                "new_operational_status": operational_status,
            },
        )
        db.commit()
        db.refresh(robot)
    return to_robot_response(robot)


def assign_user(
    db: Session,
    *,
    actor: User,
    robot_uid: str,
    user_id: int,
    current_password: str | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> RobotUserResponse:
    require_admin_with_reauth(actor, current_password)
    robot = robot_repo.get_robot_by_uid(db, robot_uid)
    if robot is None:
        raise AppError(404, "not_found")
    user = user_repo.get_user(db, user_id)
    if user is None or user.status == "deleted":
        raise AppError(404, "not_found")
    if user.status != "active":
        raise AppError(
            409,
            "conflict",
            errors=[{"field": "user_id", "message": "User is not active"}],
        )
    existing = robot_repo.get_active_user_assignment(db, robot.id, user.id)
    if existing is not None:
        raise AppError(
            409,
            "conflict",
            errors=[
                {"field": "user_id", "message": "User is already assigned to this robot"}
            ],
        )
    assignment = RobotUserAssignment(
        robot_id=robot.id,
        user_id=user.id,
        assigned_by_user_id=actor.id,
    )
    robot_repo.add_user_assignment(db, assignment)
    audit_service.record_event(
        db,
        "robot_user_assigned",
        actor_user_id=actor.id,
        target_user_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"robot_uid": robot.robot_uid, "user_id": user.id},
    )
    db.commit()
    db.refresh(assignment)
    role_name = user.primary_role_name or ""
    return RobotUserResponse(
        robot_uid=robot.robot_uid,
        user_id=user.id,
        username=user.username,
        role=role_name,
        assigned_at=assignment.assigned_at,
    )


def list_assigned_users(
    db: Session, *, actor: User, robot_uid: str
) -> RobotUserListResponse:
    require_administrator(actor)
    robot = robot_repo.get_robot_by_uid(db, robot_uid)
    if robot is None:
        raise AppError(404, "not_found")
    rows = robot_repo.list_active_user_assignments(db, robot.id)
    items = [
        RobotUserResponse(
            robot_uid=robot.robot_uid,
            user_id=user.id,
            username=user.username,
            role=user.primary_role_name or "",
            assigned_at=assignment.assigned_at,
        )
        for assignment, user in rows
    ]
    return RobotUserListResponse(items=items, total=len(items))


def remove_user(
    db: Session,
    *,
    actor: User,
    robot_uid: str,
    user_id: int,
    current_password: str | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    require_admin_with_reauth(actor, current_password)
    robot = robot_repo.get_robot_by_uid(db, robot_uid)
    if robot is None:
        raise AppError(404, "not_found")
    assignment = robot_repo.get_active_user_assignment(db, robot.id, user_id)
    if assignment is None:
        raise AppError(404, "not_found")
    robot_repo.remove_user_assignment(db, assignment)
    audit_service.record_event(
        db,
        "robot_user_removed",
        actor_user_id=actor.id,
        target_user_id=user_id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"robot_uid": robot.robot_uid, "user_id": user_id},
    )
    db.commit()
