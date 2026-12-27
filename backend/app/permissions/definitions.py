"""Approved roles and permission definitions for FarmTwin (M01).

FR-M01-02 defines exactly three roles: administrator, operator, viewer.
Permissions map role actions from SEC-AUTH. Seed data must match this file.
"""

from __future__ import annotations

ROLE_DEFINITIONS: dict[str, dict] = {
    "administrator": {
        "description": "Full access, including user, role, permission, device and settings management",
        "is_system": True,
    },
    "operator": {
        "description": "View data and perform approved field operations",
        "is_system": True,
    },
    "viewer": {
        "description": "Read-only access to dashboards, history and advisory",
        "is_system": True,
    },
}

APPROVED_ROLE_NAMES = tuple(ROLE_DEFINITIONS.keys())

PERMISSION_DEFINITIONS: list[dict[str, str]] = [
    {"name": "users:read", "resource": "users", "action": "read", "description": "List and view user accounts"},
    {"name": "users:create", "resource": "users", "action": "create", "description": "Create user accounts"},
    {"name": "users:update", "resource": "users", "action": "update", "description": "Update user accounts, roles and status"},
    {"name": "users:delete", "resource": "users", "action": "delete", "description": "Delete or anonymise user accounts"},
    {"name": "roles:read", "resource": "roles", "action": "read", "description": "List and view roles"},
    {"name": "roles:create", "resource": "roles", "action": "create", "description": "Create roles when custom roles are enabled"},
    {"name": "roles:update", "resource": "roles", "action": "update", "description": "Update role details"},
    {"name": "permissions:read", "resource": "permissions", "action": "read", "description": "List permissions and role mappings"},
    {"name": "roles:manage_permissions", "resource": "roles", "action": "manage_permissions", "description": "Change permissions assigned to a role"},
    {"name": "dashboard:view", "resource": "dashboard", "action": "view", "description": "View dashboard and live data"},
    {"name": "history:view", "resource": "history", "action": "view", "description": "View history and export data"},
    {"name": "advisory:view", "resource": "advisory", "action": "view", "description": "View advisory content"},
    {"name": "movement:control", "resource": "movement", "action": "control", "description": "Send rover movement commands"},
    {"name": "pump:control", "resource": "pump", "action": "control", "description": "Switch the pump on or off"},
    {"name": "alerts:manage", "resource": "alerts", "action": "manage", "description": "Acknowledge or clear alerts"},
    {"name": "ai:upload", "resource": "ai", "action": "upload", "description": "Upload images for AI screening"},
    {"name": "fertilizer:submit", "resource": "fertilizer", "action": "submit", "description": "Submit fertilizer input"},
    {"name": "devices:manage", "resource": "devices", "action": "manage", "description": "Register, edit and disable devices"},
    {"name": "locations:manage", "resource": "locations", "action": "manage", "description": "Create and update farm boundaries, zones and sensor positions"},
    {"name": "settings:manage", "resource": "settings", "action": "manage", "description": "Change settings and thresholds"},
]

ALL_PERMISSION_NAMES = [item["name"] for item in PERMISSION_DEFINITIONS]

ROLE_PERMISSIONS: dict[str, list[str]] = {
    "administrator": list(ALL_PERMISSION_NAMES),
    "operator": [
        "dashboard:view",
        "history:view",
        "advisory:view",
        "movement:control",
        "pump:control",
        "alerts:manage",
        "ai:upload",
        "fertilizer:submit",
        "locations:manage",
    ],
    "viewer": ["dashboard:view", "history:view", "advisory:view"],
}
