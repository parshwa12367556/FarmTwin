"""M01 authentication and user management initial schema.

Revision ID: ef0620edcd78
Revises:
Create Date: 2026-12-22
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Sequence, Union

from alembic import context, op
import sqlalchemy as sa

from app.database.types import CaseInsensitiveString

revision: str = "ef0620edcd78"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ROLE_ROWS = [
    ("administrator", "Full access, including user, role, permission, device and settings management", True, True),
    ("operator", "View data and perform approved field operations", True, True),
    ("viewer", "Read-only access to dashboards, history and advisory", True, True),
]

PERMISSION_ROWS = [
    ("users:read", "users", "read", "List and view user accounts"),
    ("users:create", "users", "create", "Create user accounts"),
    ("users:update", "users", "update", "Update user accounts, roles and status"),
    ("users:delete", "users", "delete", "Delete or anonymise user accounts"),
    ("roles:read", "roles", "read", "List and view roles"),
    ("roles:create", "roles", "create", "Create roles when custom roles are enabled"),
    ("roles:update", "roles", "update", "Update role details"),
    ("permissions:read", "permissions", "read", "List permissions and role mappings"),
    ("roles:manage_permissions", "roles", "manage_permissions", "Change permissions assigned to a role"),
    ("dashboard:view", "dashboard", "view", "View dashboard and live data"),
    ("history:view", "history", "view", "View history and export data"),
    ("advisory:view", "advisory", "view", "View advisory content"),
    ("movement:control", "movement", "control", "Send rover movement commands"),
    ("pump:control", "pump", "control", "Switch the pump on or off"),
    ("alerts:manage", "alerts", "manage", "Acknowledge or clear alerts"),
    ("ai:upload", "ai", "upload", "Upload images for AI screening"),
    ("fertilizer:submit", "fertilizer", "submit", "Submit fertilizer input"),
    ("devices:manage", "devices", "manage", "Register, edit and disable devices"),
    ("locations:manage", "locations", "manage", "Create and update farm boundaries, zones and sensor positions"),
    ("settings:manage", "settings", "manage", "Change settings and thresholds"),
]

ROLE_PERMISSIONS = {
    "administrator": [row[0] for row in PERMISSION_ROWS],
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


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS citext")
    op.create_table(
        "permissions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("resource", sa.String(length=50), nullable=False),
        sa.Column("action", sa.String(length=50), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_permissions")),
        sa.UniqueConstraint("name", name=op.f("uq_permissions_name")),
        sa.UniqueConstraint("resource", "action", name="uq_permissions_resource_action"),
    )
    op.create_table(
        "roles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", CaseInsensitiveString(length=50), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=True),
        sa.Column("is_system", sa.Boolean(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_roles")),
    )
    with op.batch_alter_table("roles", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_roles_name"), ["name"], unique=True)

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("username", CaseInsensitiveString(length=50), nullable=False),
        sa.Column("email", CaseInsensitiveString(length=255), nullable=True),
        sa.Column("full_name", sa.String(length=100), nullable=True),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("failed_login_attempts", sa.Integer(), nullable=False),
        sa.Column("failed_login_first_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_login_ip", sa.String(length=64), nullable=True),
        sa.Column("password_changed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('active','disabled','suspended','deleted')",
            name=op.f("ck_users_status_valid"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
    )
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_users_email"), ["email"], unique=True)
        batch_op.create_index("ix_users_status", ["status"], unique=False)
        batch_op.create_index(batch_op.f("ix_users_username"), ["username"], unique=True)

    op.create_table(
        "auth_audit_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("actor_user_id", sa.Integer(), nullable=True),
        sa.Column("target_user_id", sa.Integer(), nullable=True),
        sa.Column("username", sa.String(length=50), nullable=True),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.String(length=255), nullable=True),
        sa.Column("metadata_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["actor_user_id"],
            ["users.id"],
            name=op.f("fk_auth_audit_events_actor_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["target_user_id"],
            ["users.id"],
            name=op.f("fk_auth_audit_events_target_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_auth_audit_events")),
    )
    with op.batch_alter_table("auth_audit_events", schema=None) as batch_op:
        batch_op.create_index(
            "ix_auth_audit_actor_created", ["actor_user_id", "created_at"], unique=False
        )
        batch_op.create_index(
            "ix_auth_audit_event_type_created", ["event_type", "created_at"], unique=False
        )
        batch_op.create_index(
            batch_op.f("ix_auth_audit_events_created_at"), ["created_at"], unique=False
        )

    op.create_table(
        "auth_sessions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("session_key", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("refresh_token_hash", sa.String(length=64), nullable=False),
        sa.Column("refresh_expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_reason", sa.String(length=50), nullable=True),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_auth_sessions_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_auth_sessions")),
        sa.UniqueConstraint(
            "refresh_token_hash", name=op.f("uq_auth_sessions_refresh_token_hash")
        ),
        sa.UniqueConstraint("session_key", name=op.f("uq_auth_sessions_session_key")),
    )
    with op.batch_alter_table("auth_sessions", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_auth_sessions_user_id"), ["user_id"], unique=False
        )
        batch_op.create_index(
            "ix_auth_sessions_user_revoked", ["user_id", "revoked_at"], unique=False
        )

    op.create_table(
        "mfa_credentials",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("secret_encrypted", sa.String(length=512), nullable=False),
        sa.Column("recovery_codes_hashed", sa.Text(), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), nullable=False),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_mfa_credentials_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_mfa_credentials")),
        sa.UniqueConstraint("user_id", name=op.f("uq_mfa_credentials_user_id")),
    )

    op.create_table(
        "password_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_password_history_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_password_history")),
    )
    with op.batch_alter_table("password_history", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_password_history_user_id"), ["user_id"], unique=False
        )

    op.create_table(
        "password_reset_tokens",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("requested_ip", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_password_reset_tokens_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_password_reset_tokens")),
        sa.UniqueConstraint(
            "token_hash", name=op.f("uq_password_reset_tokens_token_hash")
        ),
    )
    with op.batch_alter_table("password_reset_tokens", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_password_reset_tokens_user_id"), ["user_id"], unique=False
        )
        batch_op.create_index(
            "ix_password_reset_user_used", ["user_id", "used_at"], unique=False
        )

    op.create_table(
        "role_permissions",
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.Column("permission_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["permission_id"],
            ["permissions.id"],
            name=op.f("fk_role_permissions_permission_id_permissions"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["role_id"],
            ["roles.id"],
            name=op.f("fk_role_permissions_role_id_roles"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("role_id", "permission_id", name=op.f("pk_role_permissions")),
    )
    op.create_table(
        "user_roles",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["role_id"],
            ["roles.id"],
            name=op.f("fk_user_roles_role_id_roles"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_user_roles_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", "role_id", name=op.f("pk_user_roles")),
    )

    # Seed approved roles and permissions (no user accounts or passwords).
    now = datetime.now(timezone.utc)
    roles_table = sa.table(
        "roles",
        sa.column("name", sa.String),
        sa.column("description", sa.String),
        sa.column("is_system", sa.Boolean),
        sa.column("is_active", sa.Boolean),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    op.bulk_insert(
        roles_table,
        [
            {
                "name": name,
                "description": description,
                "is_system": is_system,
                "is_active": is_active,
                "created_at": now,
                "updated_at": now,
            }
            for name, description, is_system, is_active in ROLE_ROWS
        ],
    )
    permissions_table = sa.table(
        "permissions",
        sa.column("name", sa.String),
        sa.column("resource", sa.String),
        sa.column("action", sa.String),
        sa.column("description", sa.String),
        sa.column("created_at", sa.DateTime(timezone=True)),
    )
    op.bulk_insert(
        permissions_table,
        [
            {
                "name": name,
                "resource": resource,
                "action": action,
                "description": description,
                "created_at": now,
            }
            for name, resource, action, description in PERMISSION_ROWS
        ],
    )
    bind = op.get_bind()
    if context.is_offline_mode():
        # Offline SQL generation has no live connection: bulk_insert assigns
        # sequential primary keys starting at 1 in insertion order.
        role_ids = {row[0]: idx for idx, row in enumerate(ROLE_ROWS, start=1)}
        permission_ids = {row[0]: idx for idx, row in enumerate(PERMISSION_ROWS, start=1)}
    else:
        role_ids = dict(bind.execute(sa.text("SELECT name, id FROM roles")).all())
        permission_ids = dict(bind.execute(sa.text("SELECT name, id FROM permissions")).all())
    rp_table = sa.table(
        "role_permissions",
        sa.column("role_id", sa.Integer),
        sa.column("permission_id", sa.Integer),
        sa.column("created_at", sa.DateTime(timezone=True)),
    )
    rows = []
    for role_name, permission_names in ROLE_PERMISSIONS.items():
        for permission_name in permission_names:
            rows.append(
                {
                    "role_id": role_ids[role_name],
                    "permission_id": permission_ids[permission_name],
                    "created_at": now,
                }
            )
    op.bulk_insert(rp_table, rows)

    # Audit records are append-only (SEC-351 / SEC-354).
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            "CREATE OR REPLACE FUNCTION ft_auth_audit_events_append_only() "
            "RETURNS TRIGGER AS $$ "
            "BEGIN RAISE EXCEPTION 'auth_audit_events is append-only'; END; "
            "$$ LANGUAGE plpgsql"
        )
        op.execute(
            "CREATE TRIGGER auth_audit_events_no_update "
            "BEFORE UPDATE ON auth_audit_events "
            "FOR EACH ROW EXECUTE FUNCTION ft_auth_audit_events_append_only()"
        )
        op.execute(
            "CREATE TRIGGER auth_audit_events_no_delete "
            "BEFORE DELETE ON auth_audit_events "
            "FOR EACH ROW EXECUTE FUNCTION ft_auth_audit_events_append_only()"
        )
    else:
        op.execute(
            "CREATE TRIGGER IF NOT EXISTS auth_audit_events_no_update "
            "BEFORE UPDATE ON auth_audit_events "
            "BEGIN SELECT RAISE(ABORT, 'auth_audit_events is append-only'); END"
        )
        op.execute(
            "CREATE TRIGGER IF NOT EXISTS auth_audit_events_no_delete "
            "BEFORE DELETE ON auth_audit_events "
            "BEGIN SELECT RAISE(ABORT, 'auth_audit_events is append-only'); END"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP TRIGGER IF EXISTS auth_audit_events_no_delete ON auth_audit_events")
        op.execute("DROP TRIGGER IF EXISTS auth_audit_events_no_update ON auth_audit_events")
        op.execute("DROP FUNCTION IF EXISTS ft_auth_audit_events_append_only()")
    else:
        op.execute("DROP TRIGGER IF EXISTS auth_audit_events_no_delete")
        op.execute("DROP TRIGGER IF EXISTS auth_audit_events_no_update")
    op.drop_table("user_roles")
    op.drop_table("role_permissions")
    with op.batch_alter_table("password_reset_tokens", schema=None) as batch_op:
        batch_op.drop_index("ix_password_reset_user_used")
        batch_op.drop_index(batch_op.f("ix_password_reset_tokens_user_id"))
    op.drop_table("password_reset_tokens")
    with op.batch_alter_table("password_history", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_password_history_user_id"))
    op.drop_table("password_history")
    op.drop_table("mfa_credentials")
    with op.batch_alter_table("auth_sessions", schema=None) as batch_op:
        batch_op.drop_index("ix_auth_sessions_user_revoked")
        batch_op.drop_index(batch_op.f("ix_auth_sessions_user_id"))
    op.drop_table("auth_sessions")
    with op.batch_alter_table("auth_audit_events", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_auth_audit_events_created_at"))
        batch_op.drop_index("ix_auth_audit_event_type_created")
        batch_op.drop_index("ix_auth_audit_actor_created")
    op.drop_table("auth_audit_events")
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_users_username"))
        batch_op.drop_index("ix_users_status")
        batch_op.drop_index(batch_op.f("ix_users_email"))
    op.drop_table("users")
    with op.batch_alter_table("roles", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_roles_name"))
    op.drop_table("roles")
    op.drop_table("permissions")
