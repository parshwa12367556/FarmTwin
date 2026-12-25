# M05 – API Documentation (Environmental Monitoring)

| Field | Value |
|---|---|
| Document ID | M05-API |
| Title | M05 Environmental Monitoring API |
| Version | 1.0.0 |
| Status | Implemented and tested |
| Date | 2026-12-25 |

API base path: `/api/v1`. Interactive OpenAPI: `/docs`, `/openapi.json`.
M05 operations carry the tag `M05 Environment`. Application version is
`0.5.0`.

## 1. Authentication and Common Rules

- Read and threshold routes use M01 bearer tokens. Ingest uses device headers
  `X-Device-Id` and `X-Device-Secret` from M02; a user bearer token is not a
  device credential.
- Errors use the shared shape; examples:

```json
{"error": "not_found"}
{"error": "validation_error", "field": "temperature_c", "message": "Air temperature must be between -40 and 80 degrees C"}
{"error": "invalid_device_credentials"}
{"error": "replay_detected"}
{"error": "rate_limited"}
```

- Timestamps are UTC and returned in ISO 8601 with `Z`.
- Pagination: `limit` default 20 (1..100), `offset` default 0 (>= 0).
- Body limit: telemetry JSON body at most 4096 bytes by default
  (`FT_ENVIRONMENT_TELEMETRY_MAX_REQUEST_BODY_BYTES`); larger bodies get 413.

## 2. POST `/devices/{device_id}/environment-telemetry`

Ingest environmental telemetry for an active M02 device.

Headers: `X-Device-Id` (must equal path `device_id`), `X-Device-Secret`.
Rate limit: per device + client IP (`FT_ENVIRONMENT_INGEST_RATE_LIMIT_PER_MINUTE`,
default 120/min) plus the shared device-auth limit.

Request body (one payload):

```json
{
  "schema_version": "1",
  "msg_id": "msg-env-20261225-0001",
  "ts": "2026-12-25T10:15:00Z",
  "source": "measured",
  "temperature_c": 28.5,
  "humidity_percent": 64.0,
  "rain_status": "dry"
}
```

| Field | Type | Required | Rules |
|---|---|---|---|
| `schema_version` | string | Yes | Must be `"1"`. |
| `msg_id` | string | Yes | 8..64 chars from `A-Z a-z 0-9 _ . : -`; unique per device. |
| `ts` | string | Yes | ISO 8601 device timestamp; within `FT_HEARTBEAT_MAX_CLOCK_SKEW_SECONDS` of server time. |
| `source` | string | Yes | `measured` or `simulated`; simulator must send `simulated`, rover must send `measured`. |
| `temperature_c` | number or null | Conditional | -40..80 °C (DHT22 range). |
| `humidity_percent` | number or null | Conditional | 0..100 %. |
| `rain_status` | string or null | Conditional | `dry` or `rain`. |

At least one of `temperature_c`, `humidity_percent`, `rain_status` must be
non-null (partial readings are allowed). Extra fields are forbidden; there is
no `rainfall_mm` input.

Response `200`:

```json
{
  "accepted": true,
  "device_id": "dev-0123456789abcdef",
  "message_id": "msg-env-20261225-0001",
  "schema_version": "1",
  "recorded_at": "2026-12-25T10:15:00Z",
  "received_at": "2026-12-25T10:15:01Z",
  "source": "measured",
  "temperature_c": 28.5,
  "humidity_percent": 64.0,
  "rain_status": "dry"
}
```

Errors: `401 invalid_device_credentials` (missing, mismatched or invalid
headers, inactive device); `422 validation_error` (schema, range, timestamp
skew, source rule); `409 replay_detected`; `413 payload_too_large`;
`429 rate_limited`.

An accepted ingest also updates the device's M02 `last_seen_at`, `last_ip`
and credential `last_used_at`. Rejections for schema values, ranges, skew and
source write an `environment_reading_rejected` audit event; duplicate
messages write `environment_telemetry_replayed`.

## 3. GET `/environment/latest`

Permission: `dashboard:view`. Rate limit: per user
(`FT_ENVIRONMENT_RATE_LIMIT_PER_MINUTE`, default 120/min). Returns one item
per accessible device, including devices with no readings or inactive
devices, ordered by device ID. Non-admin users see only devices on assigned
robots; unassigned devices are visible to administrators only.

Query: `limit` (default 20, 1..100), `offset` (default 0, >= 0).

Response `200`:

```json
{
  "generated_at": "2026-12-25T10:16:00Z",
  "stale_timeout_seconds": 30,
  "items": [
    {
      "device_id": "dev-0123456789abcdef",
      "device_name": "Field Node A",
      "device_type": "rover",
      "registration_status": "active",
      "associated_robot_uid": "rb-0123456789abcdef",
      "temperature_c": 28.5,
      "humidity_percent": 64.0,
      "rain_status": "dry",
      "recorded_at": "2026-12-25T10:15:00Z",
      "received_at": "2026-12-25T10:15:01Z",
      "source": "measured",
      "schema_version": "1",
      "age_seconds": 59,
      "stale": false,
      "freshness_status": "fresh",
      "sensor_available": true
    }
  ],
  "total": 1,
  "limit": 20,
  "offset": 0
}
```

States: `fresh`, `stale`, `no_data`, `disabled` as defined in
`M05_Module_Specification.md`. For `no_data` and `disabled`, reading fields
are `null`, `sensor_available` is `false` and `stale` is `false`; values from
an old reading are not returned for a disabled device.

## 4. GET `/devices/{device_id}/environment/readings`

Permission: `history:view`. Rate limit: the shared M05 per-user read limit.
The device must exist and be accessible to the actor, otherwise `404`.

Query:

| Parameter | Default | Rules |
|---|---|---|
| `limit` | 20 | 1..100. |
| `offset` | 0 | >= 0. |
| `from` | none | ISO 8601; inclusive lower bound on `recorded_at`. Naive values are treated as UTC. |
| `to` | none | ISO 8601; inclusive upper bound on `recorded_at`. |

Invalid timestamps or `from > to` return 422. Items are ordered newest first
(`recorded_at DESC, id DESC`).

Response `200`:

```json
{
  "generated_at": "2026-12-25T10:20:00Z",
  "device_id": "dev-0123456789abcdef",
  "items": [
    {
      "message_id": "msg-env-20261225-0001",
      "device_id": "dev-0123456789abcdef",
      "schema_version": "1",
      "recorded_at": "2026-12-25T10:15:00Z",
      "received_at": "2026-12-25T10:15:01Z",
      "source": "measured",
      "temperature_c": 28.5,
      "humidity_percent": 64.0,
      "rain_status": "dry"
    }
  ],
  "total": 1,
  "limit": 20,
  "offset": 0
}
```

## 5. GET `/devices/{device_id}/environment/thresholds`

Permission: `dashboard:view`; device object scope applies (404 otherwise).
Returns the stored thresholds or a `configured: false` response with all
values `null` when none exist.

```json
{
  "device_id": "dev-0123456789abcdef",
  "configured": true,
  "temperature_min_c": 10.0,
  "temperature_max_c": 35.0,
  "humidity_min_percent": 40.0,
  "humidity_max_percent": 80.0,
  "updated_at": "2026-12-25T10:25:00Z"
}
```

## 6. PUT `/devices/{device_id}/environment/thresholds`

Permission: `settings:manage`, administrator role, and correct
`current_password` (M01 re-authentication). Partial updates are allowed; only
supplied threshold fields change. Configuration only; no alert is generated.

Request:

```json
{
  "temperature_min_c": 10.0,
  "temperature_max_c": 35.0,
  "humidity_min_percent": 40.0,
  "humidity_max_percent": 80.0,
  "current_password": "<admin password>"
}
```

Each threshold is optional in the request; `current_password` is required.
Temperature values are -40..80, humidity values are 0..100, and min must not
exceed max. Invalid values return 422; missing password returns 422; wrong
password returns `403 reauthentication_failed`; non-admin or missing
`settings:manage` returns `403 forbidden`.

Response `200`: same shape as GET. Audit event:
`environment_device_thresholds_updated` (device public ID and changed field
names only).

## 7. Dashboard Integration

- `GET /api/v1/dashboard/environment-overview` (`dashboard:view`) returns
  real M05 latest readings scoped to the actor's accessible devices.

```json
{
  "generated_at": "2026-12-25T10:16:00Z",
  "integration": {
    "module": "M05",
    "status": "available",
    "reason": null,
    "last_updated": "2026-12-25T10:15:01Z"
  },
  "latest_readings": [
    {
      "device_id": "dev-0123456789abcdef",
      "device_name": "Field Node A",
      "associated_robot_uid": "rb-0123456789abcdef",
      "temperature_c": 28.5,
      "humidity_percent": 64.0,
      "rain_status": "dry",
      "rainfall_mm": null,
      "recorded_at": "2026-12-25T10:15:00Z",
      "received_at": "2026-12-25T10:15:01Z",
      "source": "measured",
      "schema_version": "1",
      "stale": false,
      "freshness_status": "fresh",
      "sensor_available": true
    }
  ],
  "total": 1
}
```

  `last_updated` is the latest `received_at` in scope, or `null` when no
  data exists. `rainfall_mm` is always `null` (no approved amount sensor).
- `GET /api/v1/dashboard/summary` lists `M05` in `data_sources` with
  `status: "available"` and the latest in-scope M05 `received_at` as
  `last_updated`.

## 8. Setup and Execution

```bash
cd backend
python -m pip install -r ../requirements.txt
cp ../.env.example .env
python -m alembic upgrade head
python -m uvicorn app.main:app --port 8000
```

Migration head after M05: `d5e1b8f3a2c4`. M05 adds no dependency. M05 settings
are in `.env.example` and `M05_Technical_Architecture.md`.
