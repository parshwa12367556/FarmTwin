"""SQLAlchemy models for M01 Authentication and User Management."""

from app.models.audit import AuthAuditEvent
from app.models.device import (
    Device,
    DeviceCredential,
    DeviceHeartbeatHistory,
    RobotDeviceAssociation,
)
from app.models.mfa import MfaCredential
from app.models.password_reset import PasswordResetToken
from app.models.permission import Permission
from app.models.robot import Robot, RobotUserAssignment
from app.models.role import Role, RolePermission, UserRole
from app.models.environment import EnvironmentReading, EnvironmentThreshold
from app.models.location import (
    FarmBoundary,
    FarmBoundaryRevision,
    FarmZone,
    RobotLocation,
    SensorPosition,
)
from app.models.movement import (
    MovementCommand,
    MovementSafetyEvent,
    RobotControlState,
)
from app.models.session import AuthSession
from app.models.soil import (
    CropSoilProfile,
    SoilCalibration,
    SoilReading,
    SoilThreshold,
)
from app.models.user import PasswordHistory, User

__all__ = [
    "AuthAuditEvent",
    "AuthSession",
    "CropSoilProfile",
    "Device",
    "DeviceCredential",
    "DeviceHeartbeatHistory",
    "EnvironmentReading",
    "EnvironmentThreshold",
    "MovementCommand",
    "MovementSafetyEvent",
    "RobotControlState",
    "MfaCredential",
    "PasswordHistory",
    "PasswordResetToken",
    "Permission",
    "Robot",
    "RobotDeviceAssociation",
    "RobotUserAssignment",
    "Role",
    "RolePermission",
    "SoilCalibration",
    "SoilReading",
    "SoilThreshold",
    "User",
    "UserRole",
]
