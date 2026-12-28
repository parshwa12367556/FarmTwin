# M01 – Database Design

| Field | Value |
|---|---|
| Document ID | M01-DB |
| Title | M01 Authentication and User Management Database Design |
| Version | 1.0.0 |
| Status | Implemented – migration verified on temporary SQLite databases |
| Date | 2026-12-23 |
| Owner | Individual Developer (Project Owner) |
| Database | SQLite only, single file (`FT_DATABASE_URL`, default `FarmTwin.db`) |

## 1. General rules

- SQLAlchemy ORM only; no string-built SQL with user input (SEC-325).
- Foreign keys enabled on every connection with `PRAGMA foreign_keys=ON` (SEC-361).
- `PRAGMA busy_timeout=5000` and WAL journal mode on file databases (SEC-362).
- UTC datetimes stored with SQLAlchemy `DateTime(timezone=True)`.
- Cascade/restrict rules below; no existing project data was deleted or reset.
- Migration: `backend/migrations/versions/ef0620edcd78_m01_auth_initial_schema.py`.
  Upgrade creates tables, seeds 3 roles, 19 permissions, 30 role-permission
  mappings and 2 audit triggers. Downgrade drops all M01 tables. The migration
  seeds no user and no password.

## 2. Tables

### roles

| Column | Type | Notes |
|---|---|---|
| id | Integer PK | |
| name | String(50), NOCASE, unique | administrator, operator, viewer |
| description | String(255) nullable | |
| is_system | Boolean, not null | true for the 3 approved roles |
| is_active | Boolean, not null | |
| created_at, updated_at | DateTime | UTC |

### permissions

| Column | Type | Notes |
|---|---|---|
| id | Integer PK | |
| name | String(100), unique | e.g. `users:create` |
| resource | String(50), not null | e.g. `users` |
| action | String(50), not null | e.g. `create` |
| description | String(255) nullable | |
| created_at | DateTime | UTC |

Unique constraint on (`resource`, `action`).

### users

| Column | Type | Notes |
|---|---|---|
| id | Integer PK | |
| username | String(50), NOCASE, unique index | 3–50 chars, `^[A-Za-z0-9_.-]+$` |
| email | String(255), NOCASE, unique index, nullable | valid email when present |
| full_name | String(100) nullable | |
| password_hash | String(255), not null | Argon2id string only |
| status | String(20), not null, check active/disabled/suspended/deleted | |
| failed_login_attempts | Integer, not null | |
| failed_login_first_at, locked_until | DateTime nullable | UTC |
| last_login_at, last_login_ip | DateTime / String(64) nullable | |
| password_changed_at | DateTime, not null | |
| deleted_at | DateTime nullable | soft delete time |
| created_at, updated_at | DateTime | UTC |

Indexes: `ix_users_username` (unique), `ix_users_email` (unique), `ix_users_status`.
Check: `ck_users_status_valid`.

### user_roles

| Column | Type | Notes |
|---|---|---|
| user_id | Integer PK, FK users.id ON DELETE CASCADE | |
| role_id | Integer PK, FK roles.id ON DELETE RESTRICT | |
| created_at | DateTime | |

Unique (`user_id`, `role_id`). Service keeps exactly one primary role per user.

### role_permissions

| Column | Type | Notes |
|---|---|---|
| role_id | Integer PK, FK roles.id ON DELETE CASCADE | |
| permission_id | Integer PK, FK permissions.id ON DELETE CASCADE | |
| created_at | DateTime | |

Unique (`role_id`, `permission_id`).

### auth_sessions

| Column | Type | Notes |
|---|---|---|
| id | Integer PK | |
| session_key | String(36), unique, not null | UUID in access token `sid` |
| user_id | Integer, FK users.id ON DELETE CASCADE, indexed | |
| refresh_token_hash | String(64), unique, not null | HMAC-SHA-256 of opaque refresh token; legacy SHA-256 accepted during migration |
| refresh_expires_at | DateTime, not null | |
| created_at, last_used_at, revoked_at | DateTime | |
| revoked_reason | String(50) nullable | logout, password_changed, etc. |
| ip_address | String(64) nullable | |
| user_agent | String(255) nullable | |

Index: `ix_auth_sessions_user_revoked` (`user_id`, `revoked_at`).

### password_reset_tokens

| Column | Type | Notes |
|---|---|---|
| id | Integer PK | |
| user_id | Integer, FK users.id ON DELETE CASCADE, indexed | |
| token_hash | String(64), unique, not null | HMAC-SHA-256 of token; legacy SHA-256 accepted during migration |
| expires_at | DateTime, not null | |
| used_at | DateTime nullable | single use |
| requested_ip | String(64) nullable | |
| created_at | DateTime | |

Index: `ix_password_reset_user_used` (`user_id`, `used_at`).

### mfa_credentials

| Column | Type | Notes |
|---|---|---|
| id | Integer PK | |
| user_id | Integer, FK users.id ON DELETE CASCADE, unique | one per user |
| secret_encrypted | String(512), not null | Fernet-encrypted TOTP secret |
| recovery_codes_hashed | Text, not null | JSON list of HMAC-SHA-256 hashes; legacy SHA-256 entries accepted once |
| is_enabled | Boolean, not null | false until verify |
| confirmed_at | DateTime nullable | |
| created_at, updated_at | DateTime | |

### password_history

| Column | Type | Notes |
|---|---|---|
| id | Integer PK | |
| user_id | Integer, FK users.id ON DELETE CASCADE, indexed | |
| password_hash | String(255), not null | previous Argon2id hashes |
| created_at | DateTime | |

Keeps the last `FT_PASSWORD_HISTORY_COUNT` (default 3) hashes.

### auth_audit_events

| Column | Type | Notes |
|---|---|---|
| id | Integer PK | |
| event_type | String(64), not null | validated event name |
| actor_user_id | Integer, FK users.id ON DELETE SET NULL | |
| target_user_id | Integer, FK users.id ON DELETE SET NULL | |
| username | String(50) nullable | attempted/affected username |
| ip_address | String(64) nullable | |
| user_agent | String(255) nullable | |
| metadata_json | Text nullable | state changes only; no secrets |
| created_at | DateTime, not null, indexed | UTC |

Indexes: `ix_auth_audit_event_type_created`, `ix_auth_audit_actor_created`,
`ix_auth_audit_events_created_at`.

Append-only protection: SQLite triggers `auth_audit_events_no_update` and
`auth_audit_events_no_delete` raise an abort error on UPDATE/DELETE. The
repository exposes insert/list only.

## 3. Retention and deletion

- User deletion is a soft delete: `status=deleted`, anonymised username,
  removed email/full name, random unusable password hash, revoked sessions,
  invalidated reset tokens, removed MFA credential. Audit history is kept.
- Password reset tokens are marked used and expire after
  `FT_RESET_TOKEN_MINUTES` (default 15).
- Sessions remain in the table as revoked history; active queries filter
  revoked and expired rows.
- Backup before migration/restore remains a deployment step (SEC-358); this
  module was tested on empty temporary databases only.
