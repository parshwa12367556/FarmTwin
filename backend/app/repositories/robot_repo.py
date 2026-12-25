"""Robot repository: parameterised SQLAlchemy queries only (SEC-325)."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.base import utcnow
from app.models.robot import Robot, RobotUserAssignment
from app.models.user import User


def get_robot(db: Session, robot_id: int) -> Robot | None:
    return db.get(Robot, robot_id)


def get_robot_by_uid(db: Session, robot_uid: str) -> Robot | None:
    return db.scalars(select(Robot).where(Robot.robot_uid == robot_uid)).first()


def robots_by_ids(db: Session, robot_ids: list[int]) -> dict[int, Robot]:
    if not robot_ids:
        return {}
    rows = list(
        db.scalars(select(Robot).where(Robot.id.in_(robot_ids))).all()
    )
    return {row.id: row for row in rows}


def robot_uid_exists(db: Session, robot_uid: str) -> bool:
    return db.scalar(select(func.count(Robot.id)).where(Robot.robot_uid == robot_uid)) > 0


def list_robots(
    db: Session,
    *,
    limit: int,
    offset: int,
    status: str | None = None,
    operational_status: str | None = None,
    search: str | None = None,
    allowed_robot_ids: set[int] | None = None,
) -> tuple[list[Robot], int]:
    if allowed_robot_ids is not None and not allowed_robot_ids:
        return [], 0
    query = select(Robot)
    count_query = select(func.count(Robot.id))
    if allowed_robot_ids is not None:
        query = query.where(Robot.id.in_(allowed_robot_ids))
        count_query = count_query.where(Robot.id.in_(allowed_robot_ids))
    if status:
        query = query.where(Robot.status == status)
        count_query = count_query.where(Robot.status == status)
    if operational_status:
        query = query.where(Robot.operational_status == operational_status)
        count_query = count_query.where(Robot.operational_status == operational_status)
    if search:
        pattern = f"%{search}%"
        condition = Robot.name.like(pattern) | Robot.robot_uid.like(pattern)
        query = query.where(condition)
        count_query = count_query.where(condition)
    total = db.scalar(count_query) or 0
    items = list(
        db.scalars(query.order_by(Robot.id).limit(limit).offset(offset)).unique().all()
    )
    return items, total


def add_robot(db: Session, robot: Robot) -> Robot:
    db.add(robot)
    db.flush()
    return robot


def get_active_user_assignment(
    db: Session, robot_id: int, user_id: int
) -> RobotUserAssignment | None:
    return db.scalars(
        select(RobotUserAssignment).where(
            RobotUserAssignment.robot_id == robot_id,
            RobotUserAssignment.user_id == user_id,
            RobotUserAssignment.removed_at.is_(None),
        )
    ).first()


def list_active_user_assignments(
    db: Session, robot_id: int
) -> list[tuple[RobotUserAssignment, User]]:
    rows = db.execute(
        select(RobotUserAssignment, User)
        .join(User, User.id == RobotUserAssignment.user_id)
        .where(
            RobotUserAssignment.robot_id == robot_id,
            RobotUserAssignment.removed_at.is_(None),
        )
        .order_by(RobotUserAssignment.id)
    ).all()
    return [(row[0], row[1]) for row in rows]


def list_allowed_robot_ids(db: Session, user_id: int) -> set[int]:
    rows = db.scalars(
        select(RobotUserAssignment.robot_id).where(
            RobotUserAssignment.user_id == user_id,
            RobotUserAssignment.removed_at.is_(None),
        )
    ).all()
    return set(rows)


def add_user_assignment(
    db: Session, assignment: RobotUserAssignment
) -> RobotUserAssignment:
    db.add(assignment)
    db.flush()
    return assignment


def remove_user_assignment(
    db: Session, assignment: RobotUserAssignment
) -> RobotUserAssignment:
    assignment.removed_at = utcnow()
    db.flush()
    return assignment
