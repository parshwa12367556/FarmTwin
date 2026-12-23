# M02 – API Documentation

| Field | Value |
|---|---|
| Document ID | M02-API |
| Title | M02 Robot and Device Management API |
| Version | 1.0.0 |
| Status | Implemented and tested |
| Date | 2026-12-23 |

## 1. Conventions

- Base path: `/api/v1`.
- User routes require `Authorization: Bearer <access_token>` from M01 and the
  stated permission.
- Administrative writes also require `current_password` in the JSON body
  (SEC-305). Missing gives `403 reauthentication_required`; wrong gives
  `403 reauthentication_failed`; omitted field gives `422 validation_error`.
- Non-admin users see only robots assigned to them and their devices.
  Unauthorized objects return `404 not_found`.
- List endpoints use `limit` (1–100, default 20) and `offset` (default 0) and
  return `items`, `total`, `limit`, `offset`.
- Request bodies reject unknown fields with `422 validation_error`.
- The device secret is returned only once at device registration and credential
  rotation. No other response, log or audit metadata contains it.

## 2. Robot endpoints

| Method | Path | Permission / auth | Request body | Success |
|---|---|---|---|---|
| POST | `/robots` | `devices:manage`, administrator, re-auth | `name`, `model?`, `description?`, `operational_status?`, `current_password` | `201` RobotResponse |
| GET | `/robots` | `dashboard:view` | Query: `limit`, `offset`, `status?`, `operational_status?`, `search?` | `200` RobotListResponse |
| GET | `/robots/{robot_uid}` | `dashboard:view` + object check | — | `200` RobotResponse |
| PATCH | `/robots/{robot_uid}` | `devices:manage`, admin, re-auth | `name?`, `model?`, `description?`, `current_password` | `200` RobotResponse |
| PATCH | `/robots/{robot_uid}/status` | same | `status` (`active`/`inactive`), `current_password` | `200` RobotResponse |
| PATCH | `/robots/{robot_uid}/operational-status` | same | `operational_status` (`idle`/`operating`/`maintenance`/`fault`), `current_password` | `200` RobotResponse |
| GET | `/robots/{robot_uid}/users` | `devices:manage`, admin | — | `200` RobotUserListResponse |
| POST | `/robots/{robot_uid}/users` | same + re-auth | `user_id`, `current_password` | `201` RobotUserResponse |
| DELETE | `/robots/{robot_uid}/users/{user_id}` | same + re-auth | `current_password` | `200` MessageResponse |
| GET | `/robots/{robot_uid}/associations` | `history:view` + object check | Query `limit`, `offset` | `200` AssociationListResponse |

RobotResponse fields: `robot_uid`, `name`, `model`, `description`, `status`,
`operational_status`, `created_at`, `updated_at`.

## 3. Device and configuration endpoints

| Method | Path | Permission / auth | Request body | Success |
|---|---|---|---|---|
| POST | `/devices` | `devices:manage`, admin, re-auth | `name`, `device_type?` (`rover`/`simulator`), `description?`, `firmware_version?`, `configuration?`, `robot_uid?`, `current_password` | `201` DeviceRegistrationResponse (includes `device_secret` once) |
| GET | `/devices` | `dashboard:view` | Query: `limit`, `offset`, `robot_uid?`, `status?`, `device_type?`, `online?`, `search?` | `200` DeviceListResponse |
| GET | `/devices/{device_id}` | `dashboard:view` + object check | — | `200` DeviceResponse |
| PATCH | `/devices/{device_id}` | `devices:manage`, admin, re-auth | `name?`, `description?`, `firmware_version?`, `configuration?`, `current_password` | `200` DeviceResponse |
| PATCH | `/devices/{device_id}/status` | same | `status` (`active`/`inactive`), `current_password` | `200` DeviceResponse |
| GET | `/devices/{device_id}/status` | `dashboard:view` + object check | — | `200` DeviceStatusResponse |
| GET | `/devices/{device_id}/heartbeats` | `history:view` + object check | Query `limit`, `offset` | `200` HeartbeatHistoryResponse |

DeviceResponse fields: `device_id`, `name`, `device_type`, `description`,
`firmware_version`, `configuration`, `status`, `online`,
`connectivity_status`, `last_seen_at`, `robot_uid`, `robot_name`,
`has_active_credential`, `created_at`, `updated_at`. It never contains a
secret or hash.

DeviceStatusResponse adds `registration_status`, `seconds_since_last_seen`,
`heartbeat_timeout_seconds` and the robot fields.

Configuration must be a JSON object (max depth 5, max 50 keys/list items, max
4096 bytes by default). Secret-like key names (`password`, `secret`, `token`,
`credential`, `api_key`, `private_key`) are rejected.

## 4. Association endpoints

| Method | Path | Permission / auth | Request body | Success |
|---|---|---|---|---|
| POST | `/devices/{device_id}/associate` | `devices:manage`, admin, re-auth | `robot_uid`, `current_password` | `201` AssociationResponse |
| POST | `/devices/{device_id}/replace` | same | `new_device_id`, `current_password` | `200` AssociationResponse |
| DELETE | `/devices/{device_id}/association` | same | `current_password`, `reason?` | `200` MessageResponse |
| GET | `/devices/{device_id}/associations` | `history:view` + object check | Query `limit`, `offset` | `200` AssociationListResponse |

AssociationResponse fields: `robot_uid`, `robot_name`, `device_id`,
`device_name`, `status` (`active`/`released`), `assigned_at`, `released_at`,
`release_reason`.

## 5. Credential and heartbeat endpoints

| Method | Path | Auth | Request | Success |
|---|---|---|---|---|
| GET | `/devices/{device_id}/credentials` | `devices:manage`, admin | — | `200` metadata list, no secret or hash |
| POST | `/devices/{device_id}/credentials/rotate` | `devices:manage`, admin, re-auth | `current_password` | `200` `{device_id, device_secret, created_at}`; old credential revoked |
| POST | `/devices/{device_id}/credentials/revoke` | same | `current_password`, `reason?` | `200` MessageResponse; all active credentials revoked |
| POST | `/devices/{device_id}/heartbeat` | Device headers | Headers `X-Device-Id`, `X-Device-Secret`; body `message_id`, `device_timestamp?`, `firmware_version?` | `200` HeartbeatResponse |

HeartbeatRequest fields: `message_id` required, 8–64 chars matching
`^[A-Za-z0-9_.:-]+$`; optional `device_timestamp` (ISO UTC, skew checked);
optional `firmware_version` (`^[A-Za-z0-9._+-]{1,50}$`). Unknown fields are
rejected. Heartbeat body limit is 4096 bytes.

HeartbeatResponse: `accepted`, `device_id`, `received_at`, `online`,
`connectivity_status`, `last_seen_at`, `firmware_version`.

## 6. Error responses

| HTTP | `error` | Meaning |
|---|---|---|
| 401 | `unauthorized` | Missing/invalid/expired M01 bearer token |
| 401 | `invalid_device_credentials` | Missing/mismatched headers, unknown device, bad secret, revoked credential or inactive device (generic body; `WWW-Authenticate: Device`) |
| 403 | `forbidden` | Missing permission, non-administrator write attempt, or non-admin listing protected metadata |
| 403 | `reauthentication_required` | Administrative write without `current_password` |
| 403 | `reauthentication_failed` | Wrong `current_password` |
| 404 | `not_found` | Missing object, unauthorized object, or no active association to release |
| 409 | `conflict` | Duplicate active association, inactive robot/device, duplicate assignment, rotate while inactive, or associated replacement target |
| 409 | `replay_detected` | Heartbeat `message_id` already used for this device |
| 413 | `payload_too_large` | Body over limit (heartbeat 4 KiB, general default 1 MiB) |
| 422 | `validation_error` | Schema/field validation failure, stale clock skew, unsafe config |
| 429 | `rate_limited` | Device auth or heartbeat rate limit; includes `Retry-After` |
| 500 | `internal_error` | Unexpected server fault; generic body with request ID |

## 7. OpenAPI

FastAPI generates OpenAPI at `/openapi.json` and interactive docs at `/docs`.
Mounted M02 tags are `M02 Robots`, `M02 Devices`, `M02 Associations`,
`M02 Credentials` and `M02 Heartbeat`.
