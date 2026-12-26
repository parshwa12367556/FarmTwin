"""SQLAlchemy models for the overall FarmTwin SQLite database (M01–M22 + backups)."""

from app.models.ai import (
    AiAdvisory,
    AiInferenceResult,
    AiModelRegistry,
    AiUploadedImage,
)
from app.models.alerts import Alert, AlertRule, Notification, SafetyFault
from app.models.analytics import (
    ReportJob,
    RetentionPolicy,
    SystemSetting,
    TelemetryAggregate,
    UserSetting,
)
from app.models.audit import AuthAuditEvent
from app.models.backup import BackupRecord
from app.models.device import (
    Device,
    DeviceCredential,
    DeviceHeartbeatHistory,
    RobotDeviceAssociation,
)
from app.models.digital_twin import DigitalTwinSnapshot, DigitalTwinState
from app.models.environment import EnvironmentReading, EnvironmentThreshold
from app.models.iot import IotBrokerStatus, IotMessage
from app.models.irrigation import (
    IrrigationEvent,
    IrrigationSchedule,
    IrrigationSetting,
)
from app.models.location import (
    FarmBoundary,
    FarmBoundaryRevision,
    FarmZone,
    RobotLocation,
    SensorPosition,
)
from app.models.mfa import MfaCredential
from app.models.movement import (
    MovementCommand,
    MovementSafetyEvent,
    RobotControlState,
)
from app.models.password_reset import PasswordResetToken
from app.models.permission import Permission
from app.models.power import PowerReading, PowerThreshold
from app.models.robot import Robot, RobotUserAssignment
from app.models.role import Role, RolePermission, UserRole
from app.models.session import AuthSession
from app.models.soil import (
    CropSoilProfile,
    SoilCalibration,
    SoilReading,
    SoilThreshold,
)
from app.models.user import PasswordHistory, User
from app.models.water import WaterFlowReading, WaterTankReading, WaterThreshold

__all__ = [
    "AiAdvisory",
    "AiInferenceResult",
    "AiModelRegistry",
    "AiUploadedImage",
    "Alert",
    "AlertRule",
    "AuthAuditEvent",
    "AuthSession",
    "BackupRecord",
    "CropSoilProfile",
    "Device",
    "DeviceCredential",
    "DeviceHeartbeatHistory",
    "DigitalTwinSnapshot",
    "DigitalTwinState",
    "EnvironmentReading",
    "EnvironmentThreshold",
    "FarmBoundary",
    "FarmBoundaryRevision",
    "FarmZone",
    "IotBrokerStatus",
    "IotMessage",
    "IrrigationEvent",
    "IrrigationSchedule",
    "IrrigationSetting",
    "MfaCredential",
    "MovementCommand",
    "MovementSafetyEvent",
    "Notification",
    "PasswordHistory",
    "PasswordResetToken",
    "Permission",
    "PowerReading",
    "PowerThreshold",
    "ReportJob",
    "RetentionPolicy",
    "Robot",
    "RobotControlState",
    "RobotDeviceAssociation",
    "RobotLocation",
    "RobotUserAssignment",
    "Role",
    "RolePermission",
    "SafetyFault",
    "SensorPosition",
    "SoilCalibration",
    "SoilReading",
    "SoilThreshold",
    "SystemSetting",
    "TelemetryAggregate",
    "User",
    "UserRole",
    "UserSetting",
    "WaterFlowReading",
    "WaterTankReading",
    "WaterThreshold",
]
