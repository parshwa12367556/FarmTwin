# M01 – Permission Matrix

| Field | Value |
|---|---|
| Document ID | M01-PERM |
| Title | M01 Role and Permission Matrix |
| Version | 1.0.0 |
| Status | Implemented |
| Date | 2026-12-23 |
| Owner | Individual Developer (Project Owner) |

## 1. Roles

Exactly three approved roles exist (FR-M01-02):

| Role | Description |
|---|---|
| administrator | Full access, including user, role, permission, device and settings management |
| operator | View data and perform approved field operations |
| viewer | Read-only access to dashboards, history and advisory |

A user has exactly one primary role. Authorization is checked on the backend
for every protected route. Default is deny. Hiding a UI control is not
authorization.

## 2. Permission matrix

| Permission | Resource:Action | Administrator | Operator | Viewer |
|---|---|---|---|---|
| users:read | view/list users | Yes | No | No |
| users:create | create users | Yes | No | No |
| users:update | update users, role and status | Yes | No | No |
| users:delete | delete/anonymise users | Yes | No | No |
| roles:read | view roles | Yes | No | No |
| roles:create | create roles (disabled by default) | Yes | No | No |
| roles:update | update role details | Yes | No | No |
| permissions:read | list permissions | Yes | No | No |
| roles:manage_permissions | change role permissions | Yes | No | No |
| dashboard:view | view dashboard/live data | Yes | Yes | Yes |
| history:view | view history/export | Yes | Yes | Yes |
| advisory:view | view advisory | Yes | Yes | Yes |
| movement:control | rover movement commands | Yes | Yes | No |
| pump:control | switch pump on/off | Yes | Yes | No |
| alerts:manage | acknowledge/clear alerts | Yes | Yes | No |
| ai:upload | upload images for AI screening | Yes | Yes | No |
| fertilizer:submit | submit fertilizer input | Yes | Yes | No |
| devices:manage | register/edit/disable devices | Yes | No | No |
| settings:manage | change settings/thresholds | Yes | No | No |

Permissions for M02–M22 are defined for later route guards. Only M01 routes
exist in this batch.

## 3. M01 endpoint guard map

| Endpoint group | Required permission | Notes |
|---|---|---|
| `/auth/me`, `/auth/logout`, `/auth/sessions*`, `/auth/mfa/*`, `/auth/password/change` | Authenticated user | Own account only; session delete has object check |
| `/auth/login`, `/auth/refresh`, `/auth/password/forgot`, `/auth/password/reset` | Public with credential/token | Rate limit on login; generic responses |
| `POST /users` | `users:create` | |
| `GET /users`, `GET /users/{id}` | `users:read` | |
| `PATCH /users/{id}`, `PATCH /users/{id}/status` | `users:update` | Re-auth when changing role/status; no self role change |
| `DELETE /users/{id}` | `users:delete` | Re-auth; no self delete |
| `GET /roles`, `GET /roles/{id}`, `GET /roles/{id}/permissions` | `roles:read` | |
| `POST /roles` | `roles:create` | 403 while custom roles are disabled |
| `PATCH /roles/{id}` | `roles:update` | Re-auth; system roles cannot be deactivated |
| `GET /permissions` | `permissions:read` | |
| `PUT /roles/{id}/permissions` | `roles:manage_permissions` | Re-auth; audited with old/new permissions |

## 4. Escalation controls

- Operator/viewer cannot call any user, role or permission management route (403).
- A user cannot change their own role, even an administrator (403).
- An administrator cannot disable or delete their own account (403).
- Role/permission/status changes need the administrator's current password.
- A changed role/permission takes effect on the next request because the
  permission set is loaded from the database, not trusted from the token claim.
