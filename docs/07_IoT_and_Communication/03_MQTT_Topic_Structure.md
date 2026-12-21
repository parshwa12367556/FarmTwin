# MQTT Topic Structure

| Field | Value |
|---|---|
| Document ID | PLAN-IOT-03 |
| Title | MQTT Topic Structure |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-12 (DEC-014) |

## Topic tree (v1 baseline)

| Topic | Direction | Purpose | QoS (proposed) | Retained |
|---|---|---|---|---|
| `farmtwin/v1/{device_id}/telemetry` | Device -> backend | Sensor snapshot with source label | 0 (1 if loss seen) | No |
| `farmtwin/v1/{device_id}/status` | Device -> backend | Online/offline; offline via last will | 1 | Yes |
| `farmtwin/v1/{device_id}/ack` | Device -> backend | Command acknowledgement | 1 | No |
| `farmtwin/v1/{device_id}/event` | Device -> backend | Safety and fault events | 1 | No |
| `farmtwin/v1/{device_id}/cmd` | Backend -> device | Commands with command ID and expiry | 1 | No |

## Rules

1. A device may use only its own `{device_id}` subtree (broker ACL).
2. `v1` matches payload `schema_version`; a schema change makes a new version.
3. The command topic is never retained; a stale command must not run after reconnect.
4. Status is retained so the backend learns device state after it connects.
5. Exact payload fields: FT-DOC-25 and FT-DOC-27 (planned in Batch 4).

## Sources and status

- Source: FT-DOC-12. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
