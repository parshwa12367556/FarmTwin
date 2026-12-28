# M02 – Robot and Device Management Module Specification

| Field | Value |
|---|---|
| Document ID | M02-SPEC |
| Title | M02 Robot and Device Management Module Specification |
| Version | 1.0.0 |
| Status | Implemented and tested (M01 security verification complete) |
| Date | 2026-12-23 |
| Owner | Individual Developer (Project Owner) |

## 1. Objective

M02 provides secure backend management of FarmTwin agricultural robots and
ESP32 devices. It reuses the M01 authentication, role, permission, database and
audit foundation. It does not implement M03 or any later module.

## 2. Scope

In scope:

- Robot registration, generated unique robot identifier, listing, detail,
  update, activation/deactivation, operational status and user assignment.
- Device registration, generated unique device identifier, listing, detail,
  update, configuration, activation/deactivation, firmware tracking and
  registration/activity information.
- Secure robot-device association, history, safe replacement and release.
- Device heartbeat authentication, last-seen time, online/offline computation,
  connection timeout and inactivity detection.
- Per-device credential generation, hashed storage, one-time display, rotation
  and revocation.
- Pydantic request/response validation, consistent errors, pagination, audit
  events, rate limits and tests.

Out of scope (not implemented in M02):

- M03 dashboard, WebSocket live updates, MQTT client/broker wiring (M12),
  telemetry ingestion (M04/M05), motor/pump commands, sensor analytics,
  irrigation, GPS, AI and reports.
- Email/SMS reset delivery or other M01 functions.
- Frontend code and database engines other than SQLite.

## 3. Actors and permissions

M02 adds no new permission rows. It reuses the approved M01 permissions:

| Action | Required permission | Role rule |
|---|---|---|
| Read robot/device list, detail and connectivity status | `dashboard:view` | Any active role; non-admins see only objects on robots assigned to them |
| Read association and heartbeat history | `history:view` | Any active role; object-level check applies |
| List robot assigned users, list device credential metadata | `devices:manage` | Administrator |
| Register, update, activate/deactivate, assign users, associate, replace, release, rotate or revoke credentials | `devices:manage` + current-password re-entry | Must be the `administrator` role even if another role is granted `devices:manage` |

Object-level access: an administrator can access all robots and devices. An
operator or viewer can access only robots with an active assignment to that
user, and devices actively associated with those robots. Unauthorized objects
return `404 not_found`.

## 4. Functional requirements mapping

| Requirement area | Implemented behaviour |
|---|---|
| Robot registration and identifier | `POST /api/v1/robots` generates `rb-<16 hex>`; unique index in SQLite |
| Robot list/detail/update | Paginated list with status, operational status and search; detail by `robot_uid`; PATCH metadata |
| Robot activation/deactivation | `PATCH /api/v1/robots/{robot_uid}/status`; deactivation releases active associations with history reason `robot_inactive` |
| Robot operational status | `idle`, `operating`, `maintenance`, `fault` via `PATCH .../operational-status` |
| Authorized user association | `POST/GET/DELETE /api/v1/robots/{robot_uid}/users`; active unique assignment per robot+user; history retained |
| Device registration and identifier | `POST /api/v1/devices` generates `dev-<16 hex>`, creates an active credential, returns the plaintext secret once |
| Device list/detail/update/configuration | Paginated filters; detail; PATCH name, description, firmware version and validated JSON configuration |
| Device activation/deactivation | `PATCH /api/v1/devices/{device_id}/status`; deactivation revokes active credential(s) and releases active association; reactivation requires credential rotation |
| Firmware and registration/activity information | Firmware stored on device and updated from heartbeat; heartbeat history table; last seen/IP stored |
| Association and replacement | Associate active device to active robot; one active association per device; atomic replace; release; full history |
| Connectivity and heartbeat | Device-authenticated heartbeat; online only after accepted heartbeat within configurable timeout; last-seen/status endpoints; replay rejection |
| Device authentication and credentials | 256-bit random secret; HMAC-SHA-256 digest stored with legacy SHA-256 compatibility; custom headers; constant-time comparison; rotation/revocation; secrets never returned after creation or logged |
| Audit | Robot/device/user-assignment/credential/association/auth-failure events in append-only `auth_audit_events` |

## 5. Approved functional requirement IDs

| ID | Requirement | M02 coverage |
|---|---|---|
| FR-M02-01 | Administrator registers a device with unique ID, name and secret | Implemented: IDs and secret are server-generated; secret returned once |
| FR-M02-02 | Online/offline from heartbeat time against configurable timeout | Implemented with `FT_HEARTBEAT_TIMEOUT_SECONDS` (default 15) |
| FR-M02-03 | List devices with name, type, online state, last-seen | Implemented; type is `rover` or `simulator` |
| FR-M02-04 | Administrator edits or disables device; disabled device cannot publish accepted telemetry | Implemented: edit/disable; credential revocation and heartbeat rejection; telemetry ingestion belongs to M12 and is not in M02 |
| FR-M02-05 | Store credentials for broker authentication; never show secret after creation | Credential hash stored per device; plaintext shown only at registration/rotation; broker provisioning and ACL are M12 work |
