# IoT Architecture

| Field | Value |
|---|---|
| Document ID | PLAN-IOT-01 |
| Title | IoT Architecture |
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

## Communication topology

Device (ESP32 firmware or simulator) <-> Mosquitto broker <-> backend MQTT client <-> backend services <-> WebSocket <-> browser.

## Roles

| Role | Part | Function |
|---|---|---|
| Device or simulator | C-FW, C-SIM | Publish telemetry, status, ACK, events; subscribe to own command topic |
| Broker | C-BROKER | Authenticate clients, enforce ACLs, route messages |
| Backend client | C-MQTT | Subscribe backend topics, publish commands, pass messages to services |
| Consumer | C-WS, C-WEB | Live dashboard and Twin updates |

## Core rules

- Same topic tree and schema for firmware and simulator; `source` is set by sender (`measured` or `simulated`).
- Per-device credentials; each device uses only its own `farmtwin/v1/{device_id}/` subtree.
- Command topic is not retained; commands carry `command_id` and `expires_at`.
- Fail safe on link loss: device stops actuators; backend fails pending commands and blocks new actuator commands.
- Timing values in FT-DOC-12 are proposed starting values, `To be verified`.

Source: FT-DOC-12.

## Sources and status

- Source: FT-DOC-12. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
