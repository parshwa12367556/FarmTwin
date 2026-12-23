# M01 – Authentication and User Management Module Specification

| Field | Value |
|---|---|
| Document ID | M01-SPEC |
| Title | M01 Authentication and User Management Module Specification |
| Version | 1.0.0 |
| Status | Implemented – ready for review |
| Date | 2026-12-23 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin backend – M01 |

## 1. Purpose

M01 gives authorized users secure account management, login, sessions, role
and permission checks, password management, MFA and authentication audit logs.
It is the shared authentication/authorization base for M01 and the other 21
software modules. Only M01 endpoints are implemented in this batch.

## 2. Scope and traceability

| Requirement | Implementation |
|---|---|
| FR-M01-01 username/password login, salted hash | `auth_service.login`, Argon2id in `core/security.py` |
| FR-M01-02 three roles on every protected route | `permissions/dependencies.py`, `permissions/definitions.py`, route guards |
| FR-M01-03 time-limited access token, logout ends session | JWT access + hashed refresh in `auth_sessions`, logout revokes session |
| FR-M01-04 admin creates/disables/changes role of users | `/api/v1/users` endpoints with re-authentication |
| FR-M01-05 failed-login lockout and audit | user counters + lockout on the user row, `login_failed`/`login_locked` audit events |

M01.1–M01.8 from the module brief are covered as follows:

| Brief item | Status | Notes |
|---|---|---|
| M01.1 Account management | Implemented | Create, list, get, update, activate/deactivate, suspend/reactivate, soft delete, unique username/email, timestamps, last login. No public self-registration. |
| M01.2 Authentication | Implemented | Login, logout, password verification, access/refresh tokens, expiry, revocation, status check, generic failures. |
| M01.3 Role management | Implemented | Three approved roles; list/get/update; custom role creation disabled by default. |
| M01.4 Permission management | Implemented | 19 permission definitions, role mapping, endpoint guards, default deny, self-role change blocked, audit on changes. |
| M01.5 Password management | Implemented | Change, policy, reset workflow, expiring single-use tokens, history reuse check, audit. |
| M01.6 MFA | Implemented | TOTP enroll/verify/disable with password re-entry, 8 hashed recovery codes, encrypted secret, optional enforced-role config. |
| M01.7 Session management | Implemented | Active session list, revoke own session, expiry, refresh rotation, concurrent session cap, revoked-token detection. |
| M01.8 Audit logging | Implemented | Append-only `auth_audit_events`; events for account, login, logout, password, MFA, role/permission and session changes. |

## 3. Not implemented in M01 (by scope or dependency)

| Item | Reason |
|---|---|
| Public self-registration | Not required by approved requirements; accounts are created by administrators or the setup script. |
| Email/SMS reset-token delivery | Notification delivery is outside approved scope (BE-001 section 4). Token generation works; delivery channel is open. |
| Recovery from a lost MFA device via another channel | Administrator account deletion/recovery was not approved; disable needs password + current code. |
| Resource-level device/alert permissions for other modules | Tables/policies for M02–M22 are outside this module. Permission names and role mapping exist for later module guards. |
| Password history cleanup policy beyond configurable keep-count | Simple count limit (default 3) implemented. |
| External security scans (Gitleaks, Bandit, pip-audit, ZAP) | Not run in this task. See security control mapping. |

## 4. Architecture

Module package: `backend/app/modules/m01_auth/` (one package per module ID,
NFR-MAINT-02).

| Layer | Files |
|---|---|
| API endpoints | `app/modules/m01_auth/router.py` |
| Schemas | `app/schemas/{auth,user,role,common}.py` |
| Services | `app/services/{auth,user,role,password,mfa,session,audit,bootstrap}_service.py` |
| Permissions | `app/permissions/{definitions,dependencies}.py` |
| Repositories | `app/repositories/*_repo.py` |
| Models | `app/models/{user,role,permission,session,password_reset,mfa,audit}.py` |
| Core security/config | `app/core/{config,security,exceptions,rate_limit,cookies,logging}.py` |
| Database | `app/database/{base,session}.py`, `migrations/` |
| App entry | `app/main.py` |
| Setup CLI | `scripts/create_admin.py` |
| Tests | `backend/tests/{unit,api,security,database}/` |

Rules followed: API calls services only; repositories hold queries; no raw SQL
built from input; services commit one transaction per state change; SQLite is
the only database.

## 5. Configuration

All values come from `FT_*` environment variables (see `.env.example`).
Important values: `FT_SECRET_KEY` (required, min 32 chars), `FT_DATABASE_URL`,
token lifetimes, password policy, lockout/rate limits, `FT_ALLOW_CUSTOM_ROLES`,
`FT_MFA_REQUIRED_ROLES`, `FT_EXPOSE_RESET_TOKEN`, CORS origins and trusted hosts.
No secret or default password is in the repository.

## 6. Bootstrap

1. Copy `.env.example` to `.env` and set `FT_SECRET_KEY` and `FT_DATABASE_URL`.
2. Run `cd backend && python -m alembic upgrade head`.
3. Create the first administrator with `python scripts/create_admin.py --username <name>`
   (password prompt or `FT_ADMIN_PASSWORD` for automated setup).
   The strong password policy is enforced. No default admin exists.

MFA enforcement note: if `FT_MFA_REQUIRED_ROLES` includes a role, users with
that role cannot log in until MFA is enabled. Enroll MFA first, then enable
the setting.
