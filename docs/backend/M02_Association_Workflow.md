# M02 – Robot and Device Association Workflow

| Field | Value |
|---|---|
| Document ID | M02-WF-ASSOC |
| Title | M02 Robot and Device Association Workflow |
| Version | 1.0.0 |
| Status | Implemented and tested |
| Date | 2026-12-23 |

## 1. Robot authorisation for users

- Only an administrator can assign or remove users for a robot
  (`POST/DELETE /api/v1/robots/{robot_uid}/users`) or list assigned users.
- Assignment requires the target user to exist, not be deleted and be active.
- Duplicate active assignment is rejected with `409 conflict`.
- Removal sets `removed_at`; history is kept and the user loses access
  immediately on the next request.
- An assigned operator or viewer can read that robot, its devices, device
  status, association history and heartbeat history; they cannot call any
  administrative write route.
- Unassigned robots/devices return `404 not_found` to non-admin users, and
  non-admin device lists omit devices outside assigned robots.

## 2. Associating a device with a robot

Endpoint: `POST /api/v1/devices/{device_id}/associate`

Request: `{"robot_uid": "<robot_uid>", "current_password": "<admin-password>"}`

Checks:

1. Administrator role, `devices:manage`, and correct current password.
2. Device exists and is active (`409 conflict` if inactive).
3. Robot exists (`404` if missing) and is active (`409 conflict` if inactive).
4. Device has no active association (`409 conflict` if one exists).
5. Insert active `robot_device_associations` row and audit
   `device_associated`.

A robot can have several active devices. A device can have only one active
robot, enforced by a partial unique index in SQLite.

## 3. Safe device replacement

Endpoint: `POST /api/v1/devices/{device_id}/replace`

Request: `{"new_device_id": "<new_device_id>", "current_password": "..."}`

The `{device_id}` path is the device being replaced. The service:

1. Checks administrator role and re-authentication.
2. Loads old and new device; both must exist and be active.
3. Rejects `new_device_id` equal to the old device (`422`).
4. Requires the old device to have an active association (`404` if none) and
   the robot to be active (`409` if inactive).
5. Requires the new device to have no active association (`409` if already
   associated).
6. In one transaction: marks the old association released with reason
   `replaced_by:<new_device_id>` (max 100 chars), inserts a new active
   association for the same robot and new device, and audits `device_replaced`.
7. A failure rolls back both steps, so no partial replacement remains.

## 4. Releasing an association

Endpoint: `DELETE /api/v1/devices/{device_id}/association`

Request: `{"current_password": "...", "reason": "optional reason"}`

- Requires an active association (`404` if none).
- Marks `released_at` and `release_reason`; the row remains in history.
- Default reason is `manual_release`; audit event
  `device_association_released` is written.

## 5. Deactivation effects

- **Robot deactivated** (`PATCH /robots/{robot_uid}/status` with `inactive`):
  all active associations for that robot are released with reason
  `robot_inactive`. Each release is audited.
- **Device deactivated** (`PATCH /devices/{device_id}/status` with `inactive`):
  active credentials are revoked with reason `device_disabled`; the active
  association is released with reason `device_inactive`.
- Reactivation does not recreate old associations or credentials. Explicit
  reassociation and credential rotation are required.

## 6. History endpoints and concurrency

- `GET /api/v1/devices/{device_id}/associations` returns every association row
  for the device, newest first, with active/released status and reason.
- `GET /api/v1/robots/{robot_uid}/associations` returns every association row
  for the robot.
- Both enforce object access for non-admin users.
- Concurrent association attempts for one device to two robots are settled by
  the partial unique index: one succeeds, one fails with an integrity conflict.
