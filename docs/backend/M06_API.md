# M06 – API Documentation (Robot Movement and Control)

| Field | Value |
|---|---|
| Document ID | M06-API |
| Title | M06 Robot Movement and Control API |
| Version | 1.0.0 |
| Status | Implemented and tested |
| Date | 2026-12-25 |

API base path: `/api/v1`. Interactive OpenAPI: `/docs`, `/openapi.json`.
M06 operations carry the tag `M06 Movement`. Application version is `0.6.0`.

## 1. Authentication and Common Rules

- User routes use M01 bearer tokens. Device-facing routes use headers
  `X-Device-Id` and `X-Device-Secret`.
- Errors use the shared shape, e.g. `{"error": "device_offline"}`.
- Timestamps are UTC and returned in ISO 8601.
- Speed is a PWM duty percentage bounded by `FT_MOVEMENT_MIN_SPEED_PERCENT`
  and `FT_MOVEMENT_MAX_SPEED_PERCENT` (default 1..100). It is not an
  electrical motor rating.
- Transport is not integrated: the default adapter reports `not_integrated`
  and never claims the ESP32 received a command.

## 2. Endpoints

| Method | Path | Permission | Purpose |
|---|---|---|---|
| POST | `/devices/{device_id}/movement-commands` | `movement:control` | Submit a manual movement command. |
| POST | `/devices/{device_id}/movement-stop` | `movement:control` | Request a safe stop. |
| POST | `/devices/{device_id}/emergency-stop` | `movement:control` | Activate emergency stop. |
| POST | `/devices/{device_id}/emergency-stop/reset` | `movement:control` + admin re-auth | Reset an active emergency stop. |
| GET | `/devices/{device_id}/control-state` | `dashboard:view` | Read control availability and safety state. |
| GET | `/devices/{device_id}/movement-commands/{command_id}` | `dashboard:view` | Read one command status. |
| GET | `/robots/{robot_uid}/movement-commands` | `history:view` | List authorized command history. |
| POST | `/devices/{device_id}/movement-commands/{command_id}/ack` | device headers | Device acknowledgement. |
| POST | `/devices/{device_id}/movement-events` | device headers | Device safety event. |

## 3. Submit Movement Command

Request:

```json
{
  "action": "forward",
  "speed_percent": 50,
  "duration_seconds": 5,
  "request_id": "req-00000001"
}
```

Rules: `action` is one of `forward`, `backward`, `left`, `right`.
`speed_percent` is 1..100 and within configured limits. `duration_seconds`
is 1..300 and within configured maximum. Extra fields are forbidden.

Response `201`:

```json
{
  "command_id": "cmd-...",
  "robot_uid": "rb-...",
  "device_id": "dev-...",
  "action": "forward",
  "speed_percent": 50,
  "duration_seconds": 5,
  "status": "accepted",
  "reason": null,
  "request_id": "req-00000001",
  "transport": "not_integrated",
  "dispatch_status": "not_integrated",
  "execution_confirmed": false,
  "expires_at": "2026-12-25T06:17:58Z",
  "dispatched_at": null,
  "acknowledged_at": null,
  "finished_at": null,
  "created_at": "2026-12-25T06:17:28Z",
  "updated_at": "2026-12-25T06:17:28Z"
}
```

Errors: `401 unauthorized`/`403 forbidden`, `404 not_found`, `409`
(`device_not_associated`, `emergency_stop_active`, `obstacle_stop_active`,
`robot_inactive`, `robot_fault`, `robot_maintenance`, `device_inactive`,
`device_offline`, `duplicate_request_id`/`replay_detected`,
`command_in_progress`), `422 validation_error`, `429 rate_limited`,
`503 transport_unavailable`.

## 4. Stop, Emergency Stop and Reset

- `POST /devices/{device_id}/movement-stop` creates a `stop` command and
  cancels active movement commands.
- `POST /devices/{device_id}/emergency-stop` activates emergency stop, marks
  active commands `stopped_safety`, and creates an `emergency_stop` command.
  Reason is optional (max 200 chars).
- `POST /devices/{device_id}/emergency-stop/reset` requires administrator
  role and correct `current_password`. It clears the emergency-stop flag.

## 5. Reads

- `GET /devices/{device_id}/control-state` returns robot/device status,
  online state, `control_available`, blocked reasons, emergency/obstacle stop
  state, transport and delivery availability.
- `GET /devices/{device_id}/movement-commands/{command_id}` returns one
  command status.
- `GET /robots/{robot_uid}/movement-commands` supports filters `status`,
  `action`, `limit` (1..100) and `offset`.

## 6. Device-Facing Endpoints

- `POST /devices/{device_id}/movement-commands/{command_id}/ack` with
  `X-Device-Id` and `X-Device-Secret`. Body: `schema_version` (`"1"`),
  `msg_id`, `ts`, `status` (`accepted`, `executed`, `rejected`, `failed`),
  optional `reason`.
- `POST /devices/{device_id}/movement-events` with device headers. Body:
  `schema_version`, `msg_id`, `ts`, `source` (`measured`/`simulated`),
  `event_type` (`obstacle_stop`/`obstacle_clear`).

## 7. Command Lifecycle

Statuses: `accepted`, `dispatched`, `acknowledged`, `completed`, `rejected`,
`failed`, `timed_out`, `cancelled`, `stopped_safety`. A command is
`completed` only when the device reports `executed`. `execution_confirmed`
is true only for `completed`.

## 8. Dashboard Integration

- `GET /api/v1/dashboard/summary` lists `M06` in `data_sources` with
  `status: "available"` and the latest in-scope command `updated_at` as
  `last_updated`.