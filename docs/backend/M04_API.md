# M04 – Soil Monitoring API Documentation

| Field | Value |
|---|---|
| Document ID | M04-API |
| Title | M04 Soil Monitoring API |
| Version | 1.0.0 |
| Status | Implemented and tested |
| Date | 2026-12-24 |
| Base path | `/api/v1` |

## 1. Conventions

- User routes: M01 bearer token and role permission. Missing or invalid token
  returns `401 {"error": "unauthorized"}`; missing permission returns
  `403 {"error": "forbidden"}`.
- Device ingest route: headers `X-Device-Id` and `X-Device-Secret`. Missing,
  wrong or mismatched credentials return
  `401 {"error": "invalid_device_credentials"}` with `WWW-Authenticate: Device`.
- Timestamps are UTC ISO 8601 in responses. Request timestamps accept ISO
  8601; a value without offset is treated as UTC.
- `null` means no data. Values are never fabricated.
- Pagination: `limit` 1–100 (default 20), `offset` >= 0 (default 0). Invalid
  bounds return `422 validation_error`.
- Errors use the shared M01 generic body; no stack trace, SQL, secret or
  internal ID is returned.
- Rate limits: per device ID + client IP for ingest
  (`FT_SOIL_INGEST_RATE_LIMIT_PER_MINUTE`), per user for reads
  (`FT_SOIL_RATE_LIMIT_PER_MINUTE`). Exceeding gives
  `429 {"error": "rate_limited"}` with `Retry-After`.

## 2. Endpoint summary

| Method | Path | Access | Purpose |
|---|---|---|---|
| POST | `/devices/{device_id}/soil-telemetry` | Device headers | Ingest one soil sample |
| GET | `/soil/latest` | `dashboard:view` | Latest reading per accessible device |
| GET | `/devices/{device_id}/soil/readings` | `history:view` | Device soil history |
| GET | `/devices/{device_id}/soil/calibration` | `dashboard:view` | Current calibration |
| POST | `/devices/{device_id}/soil/calibration` | `settings:manage` + admin + re-auth | Set new calibration |
| GET | `/devices/{device_id}/soil/thresholds` | `dashboard:view` | Device thresholds |
| PUT | `/devices/{device_id}/soil/thresholds` | `settings:manage` + admin + re-auth | Update device thresholds |
| GET | `/soil/crop-profiles` | `dashboard:view` | List crop profiles |
| PUT | `/soil/crop-profiles/{crop_code}/thresholds` | `settings:manage` + admin + re-auth | Update crop thresholds |

For device paths, administrator sees all devices. Other roles see only active
devices on robots assigned to them; a missing or out-of-scope device returns
`404 {"error": "not_found"}`.

## 3. Telemetry ingest

`POST /api/v1/devices/{device_id}/soil-telemetry`

Headers: `X-Device-Id`, `X-Device-Secret`.

Request body (unknown fields rejected):

```json
{
  "schema_version": "1",
  "msg_id": "msg-soil-0001",
  "ts": "2026-12-24T09:00:00Z",
  "source": "measured",
  "soil_moisture_percent": 42.5,
  "soil_ph": 6.8
}
```

Rules:

- `schema_version`: `"1"` only.
- `msg_id`: `^[A-Za-z0-9_.:-]{8,64}$`, unique per device.
- `ts`: within `FT_HEARTBEAT_MAX_CLOCK_SKEW_SECONDS` of server time.
- `source`: `measured` or `simulated`. A `simulator` device must send
  `simulated`; a `rover` device must send `measured`.
- At least one of `soil_moisture_percent` (0–100) or `soil_ph` (0–14) is
  required. Invalid values return 422 and store nothing.
- Missing/invalid device credentials or inactive device: 401.
- Repeated `msg_id` for the same device: `409 {"error": "replay_detected"}`.

Response `200`:

```json
{
  "accepted": true,
  "device_id": "dev-...",
  "message_id": "msg-soil-0001",
  "schema_version": "1",
  "recorded_at": "2026-12-24T09:00:00Z",
  "received_at": "2026-12-24T09:00:01Z",
  "source": "measured",
  "soil_moisture_raw": 42.5,
  "soil_ph_raw": 6.8,
  "soil_moisture_calibrated": 44.75,
  "soil_ph_calibrated": 6.62,
  "calibration_date": "2026-12-20T09:00:00Z"
}
```

Calibrated values are `null` when the device has no calibration. They are
calculated as `raw * slope + offset`, rounded to 4 decimals and clamped to the
physical range.

## 4. Latest readings

`GET /api/v1/soil/latest?limit=20&offset=0`

Response:

```json
{
  "generated_at": "2026-12-24T10:00:00Z",
  "stale_timeout_seconds": 30,
  "items": [],
  "total": 0,
  "limit": 20,
  "offset": 0
}
```

Each item: `device_id`, `device_name`, `device_type`, `registration_status`,
`associated_robot_uid`, `soil_moisture_raw`, `soil_ph_raw`,
`soil_moisture_calibrated`, `soil_ph_calibrated`, `calibration_configured`,
`calibration_date`, `recorded_at`, `received_at`, `source`, `schema_version`,
`age_seconds`, `stale`, `freshness_status`, `sensor_available`.

Freshness: `fresh` (active device with a reading inside timeout), `stale`
(active device with an older reading), `no_data` (active device with no
reading; null values), `disabled` (inactive device). `stale` is `true` only
for `stale`.

## 5. Device history

`GET /api/v1/devices/{device_id}/soil/readings`

Query: `limit`, `offset`, `from` (ISO 8601, alias for `recorded_from`), `to`
(ISO 8601, alias for `recorded_to`). `from > to` returns 422.

Response: `generated_at`, `device_id`, `items`, `total`, `limit`, `offset`.
Items are ordered newest first by `recorded_at DESC, id DESC`. Each item:
`message_id`, `device_id`, `schema_version`, `recorded_at`, `received_at`,
`source`, `soil_moisture_raw`, `soil_ph_raw`, `soil_moisture_calibrated`,
`soil_ph_calibrated`, `calibration_date`.

## 6. Calibration

- `GET /api/v1/devices/{device_id}/soil/calibration` returns `device_id`,
  `configured`, `moisture_slope`, `moisture_offset`, `ph_slope`, `ph_offset`,
  `calibrated_at`, `created_at` (`configured: false` and null values when no
  calibration exists).
- `POST /api/v1/devices/{device_id}/soil/calibration` body:

```json
{
  "moisture_slope": 1.1,
  "moisture_offset": -2.0,
  "ph_slope": 0.9,
  "ph_offset": 0.5,
  "calibrated_at": "2026-12-20T09:00:00Z",
  "current_password": "<admin current password>"
}
```

Slope must be 0.01–1000 (positive), offset -1000–1000. A new calibration row
is appended; the newest calibration is used for later readings. Existing
readings keep their stored values. Audit event:
`soil_calibration_configured`.

## 7. Thresholds

- `GET /api/v1/devices/{device_id}/soil/thresholds` returns `device_id`,
  `configured`, `moisture_min_percent`, `moisture_max_percent`, `ph_min`,
  `ph_max`, `updated_at`. `configured` is `false` when no threshold value is
  set.
- `PUT /api/v1/devices/{device_id}/soil/thresholds` body: any of
  `moisture_min_percent` (0–100), `moisture_max_percent` (0–100), `ph_min`
  (0–14), `ph_max` (0–14), plus required `current_password`. Omitted fields
  keep stored values. Minimum must not exceed maximum (422 otherwise, no
  change). Audit event: `soil_device_thresholds_updated`.
- `GET /api/v1/soil/crop-profiles` returns the seven profiles with `crop_code`,
  `crop_name`, `configured`, threshold fields and `updated_at`. Thresholds
  start unset.
- `PUT /api/v1/soil/crop-profiles/{crop_code}/thresholds` uses the same body
  and rules. Unknown crop code returns 404. Audit event:
  `soil_crop_profile_updated`.

## 8. Dashboard integration

- `GET /api/v1/dashboard/soil-overview` returns `integration.module: "M04"`,
  `status: "available"`, `last_updated` and `latest_readings` (per accessible
  device: raw and calibrated values, calibration date, source, freshness).
  Documented in `M03_API.md` section 7.1.
- `GET /api/v1/dashboard/summary` lists `M04` in `data_sources` as
  `available` with `last_updated` from the newest accessible reading.

## 9. OpenAPI

Mounted tag: `M04 Soil`. API version is `0.4.0`.

## 10. Setup and execution

1. Install dependencies: `cd backend && python -m pip install -r ../requirements.txt`.
2. Copy `../.env.example` to `backend/.env` and set `FT_SECRET_KEY` and
   `FT_DATABASE_URL`. The four `FT_SOIL_*` settings have working defaults; set
   them only to change freshness or rate limits.
3. Back up an existing database with the M01 procedure, then run
   `python -m alembic upgrade head`. The head becomes `c4d9a7e1f2b3` and seeds
   the seven crop profiles.
4. Create an administrator if none exists:
   `python scripts/create_admin.py --username <name>`.
5. Start the API: `python -m uvicorn app.main:app --port 8000`. OpenAPI is at
   `/docs`.
6. Register a device through M02, then send soil telemetry with its ID and
   secret in `X-Device-Id` and `X-Device-Secret`. Read with an access token
   that has `dashboard:view` (or `history:view` for history).
7. Run the M04 tests and full regression from `backend`:
   `python -m pytest tests/api/test_m04_soil_api.py tests/api/test_m04_soil_performance.py tests/database/test_m04_soil_data_integrity.py tests/security/test_m04_soil_security.py tests/unit/test_m04_soil_unit.py`
   and `python -m pytest`.
