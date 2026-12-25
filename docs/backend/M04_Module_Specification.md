# M04 – Module Specification (Soil Monitoring)

| Field | Value |
|---|---|
| Document ID | M04-SPEC |
| Title | M04 Soil Monitoring Module Specification |
| Version | 1.0.0 |
| Status | Implemented and tested |
| Date | 2026-12-24 |
| Module | M04 Soil Monitoring (backend only) |

## 1. Purpose

M04 accepts soil telemetry from authenticated devices, stores it, and serves
soil moisture and soil pH data for the dashboard and history views. It also
stores optional calibration values and configurable soil thresholds per
device and per approved crop profile.

## 2. Scope

In scope (backend only):

- Device-authenticated soil telemetry ingest: soil moisture and soil pH.
- Latest soil reading per device, with freshness state and calibration values.
- Device soil history with UTC time-range filter and pagination.
- Calibration configuration per device (raw and calibrated values kept).
- Per-device and per-crop-profile threshold configuration.
- Integration of M04 data into M03 `/dashboard/soil-overview` and summary.

Out of scope:

- Frontend chart and dashboard pages (FR-M04-02 UI part).
- MQTT broker, topic ACL, TLS and telemetry transport (M12).
- Irrigation decisions, alerts and commands that use thresholds (M08, M13, M17).
- Farm or crop registry beyond the seven approved crop profiles.
- M05 and later modules.

## 3. Functional requirements covered

| ID | Requirement | M04 result |
|---|---|---|
| FR-M04-01 | Accept and store soil moisture and pH telemetry with device ID, UTC timestamp, source (`measured` or `simulated`) and schema version. | Implemented: `POST /devices/{device_id}/soil-telemetry`. Device headers required. Raw values, source, schema version, record time and receive time stored. |
| FR-M04-02 | Show latest soil moisture and pH and a time-series chart for a selected range. | Backend data implemented: `GET /soil/latest`, `GET /devices/{device_id}/soil/readings` (`from`/`to`), and M03 `/dashboard/soil-overview`. Chart UI is not part of this backend task. |
| FR-M04-03 | Show raw and calibrated values where calibration is configured, with calibration date. | Implemented: calibration settings stored per device; each new reading stores raw and calibrated values plus calibration reference; responses include raw, calibrated and calibration date. |
| FR-M04-04 | Store configurable moisture thresholds per device and per crop profile. | Implemented: `soil_thresholds` and `soil_crop_profiles` tables and GET/PUT endpoints. Thresholds start unset; no value is invented. |
| FR-M04-05 | Mark a sensor value as stale when no new sample arrives within a configurable time. | Implemented: `FT_SOIL_STALE_TIMEOUT_SECONDS` (default 30). `freshness_status` is `fresh`, `stale`, `no_data` or `disabled`; also shown in dashboard soil overview. |

## 4. Functional rules

1. Soil telemetry is accepted only with a valid device ID and device secret
   (`X-Device-Id`, `X-Device-Secret`) from an active device. A user bearer
   token is not accepted for ingest.
2. The device in the header must match the device in the path.
3. `schema_version` must be `"1"`. Unknown fields are rejected (422).
4. At least one of soil moisture or soil pH must be present. Moisture range is
   0–100; pH range is 0–14. Out-of-range values are rejected and not stored.
5. `ts` must be UTC or offset-aware and within the configured clock skew limit.
6. `msg_id` is unique per device. A repeated `(device_id, msg_id)` returns
   `409 replay_detected` and stores nothing.
7. Source label is fixed by device type: a `simulator` device must send
   `simulated`; a `rover` device must send `measured`.
8. The latest stored calibration for the device is applied to a new reading.
   Calibration does not change old rows.
9. Latest and history data are object-scoped: administrator sees all devices;
   other roles see only devices actively associated with robots assigned to
   them. A device outside scope returns `404` on path routes.
10. A device with no accepted reading returns `no_data` with null values. An
    inactive device returns `disabled`. No value is fabricated.
11. Thresholds are configurable and optional. A threshold update is validated
    so that minimum is not greater than maximum. Partial updates merge with
    stored values.
12. The seven approved crop profiles are seeded with no threshold values:
    `CR-SC` Sugarcane, `CR-PD` Paddy (Rice), `CR-GN` Groundnut, `CR-TU`
    Turmeric, `CR-CH` Chilli, `CR-JW` Jowar, `CR-TB` Tobacco.

## 5. Non-functional rules applied

- Parameterized SQLAlchemy queries only (SEC-325).
- Backend schema validation with 4xx and no state change (SEC-326).
- UTC timestamps on every response (SEC-354).
- Request body size limit for soil telemetry (413 above limit).
- Per-device ingest and per-user read rate limits (429 with `Retry-After`).
- No new Python dependency. No frontend change. No M01/M02 table change.

## 6. Known limits

- Live updates (WebSocket) are M12 work.
- Thresholds are stored and served, but no irrigation or alert action uses
  them yet (M08, M13, M17 are not implemented).
- Calibration applies with a linear formula and clamps to the physical range.
- The telemetry ingest route is REST only; MQTT transport is M12.
- SEC-001..SEC-300 mapping remains blocked by BLK-01.
