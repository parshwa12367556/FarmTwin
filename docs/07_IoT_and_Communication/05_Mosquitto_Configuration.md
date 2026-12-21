# Mosquitto Configuration

| Field | Value |
|---|---|
| Document ID | PLAN-IOT-05 |
| Title | Mosquitto Configuration |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from SEC-IOT (DEC-014) |

## Broker configuration rules (proposed)

| Item | Rule |
|---|---|
| Anonymous access | Disabled; every client needs a username and password |
| Accounts | One backend account; one account per device (separate IDs for rover and each simulator) |
| Password file | Local protected file; readable only by broker; not in git or docs |
| Bind address | localhost in development; LAN only with authentication for hardware tests; never the public internet |
| ACL | Each device account: only its own `farmtwin/v1/{device_id}/` subtree; backend account: read telemetry/status/ack/event, write all `cmd` topics |
| TLS | Use for any network deployment that supports it; loopback development is a recorded exception |
| Limits | Broker message size and per-device rate limits; backend repeats checks |
| Device disable | Remove or block broker account; backend rejects messages |
| Logs | Connection and disconnection logged; no passwords in logs |

ACL table and command validation detail: `15_Security_and_Privacy/08_MQTT_AND_ESP32_SECURITY.md`, Sections 2–3. Status: Proposed design. No broker configuration file exists yet.

## Sources and status

- Source: SEC-IOT. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
