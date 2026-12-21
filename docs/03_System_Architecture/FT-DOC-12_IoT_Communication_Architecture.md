# FT-DOC-12 – IoT Communication Architecture

| Field | Value |
|---|---|
| Document ID | FT-DOC-12 |
| Title | IoT Communication Architecture |
| Version | 0.1.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (Batch 3) |

## 1. Purpose

This document describes how the rover firmware and the simulator exchange telemetry, commands, acknowledgements, status and events with the backend through MQTT, and how the backend pushes live updates to the dashboard. Exact topics, payloads and WebSocket events are fixed in FT-DOC-25, FT-DOC-26 and FT-DOC-27 (Batch 4). This document gives the architecture and rules.

## 2. Communication topology

```mermaid
flowchart LR
    subgraph ROVER["Rover (or simulator)"]
        FW["C-FW firmware / C-SIM simulator"]
        SEN["Sensors + actuators"]
    end
    subgraph LAPTOP["Development laptop"]
        BRK["C-BROKER: Mosquitto 1883 (localhost)"]
        MQ["C-MQTT: Paho client"]
        API["C-API + C-INGEST + C-CMD"]
        WS["C-WS"]
        WEB["C-WEB browser"]
    end
    SEN --> FW
    FW <-->|MQTT v1 topics| BRK
    BRK <-->|MQTT v1 topics| MQ
    MQ <--> API
    API --> WS
    WS <-->|WebSocket /ws| WEB
```

Figure FT-DOC-12-1: Communication topology. Source: `diagrams/FT-DOC-12_Fig-1.mmd`.

Roles:

| Role | Part | Function |
|---|---|---|
| Publisher/subscriber | C-FW, C-SIM | Publish telemetry, status, ACK, events; subscribe to own command topic |
| Broker | C-BROKER | Authenticate clients, enforce topic permissions, route messages |
| Client | C-MQTT | Subscribe backend topics, publish commands, validate and hand off to services |
| Consumer | C-WS, C-WEB | Live dashboard and Digital Twin updates over WebSocket |

## 3. Topic tree (baseline for Batch 4)

| Topic | Direction | Purpose | QoS (proposed) | Retained |
|---|---|---|---|---|
| `farmtwin/v1/{device_id}/telemetry` | Device → backend | Sensor snapshot with source label | 0 (1 if loss seen) | No |
| `farmtwin/v1/{device_id}/status` | Device → backend | Online/offline state; offline via last will | 1 | Yes |
| `farmtwin/v1/{device_id}/ack` | Device → backend | Command acknowledgement | 1 | No |
| `farmtwin/v1/{device_id}/event` | Device → backend | Safety and fault events | 1 | No |
| `farmtwin/v1/{device_id}/cmd` | Backend → device | Commands with command ID and expiry | 1 | No |

Rules:

1. Every device uses only its own `{device_id}` subtree. Mosquitto ACLs enforce this (NFR-SEC-04).
2. Topic version `v1` matches the payload `schema_version`. A schema change makes a new version, not a silent edit (FR-M12-02).
3. The command topic is not retained. A stale command must never run after reconnect.
4. The status topic is retained so the backend learns device state right after it connects.

## 4. Message types (summary)

| Type | Key fields (baseline) | Detail |
|---|---|---|
| Telemetry | `schema_version`, `msg_id`, `device_id`, `ts`, `source` (measured/simulated), `sensors` | FT-DOC-27 |
| Command | `schema_version`, `command_id`, `device_id`, `type`, `params`, `issued_at`, `expires_at` | FT-DOC-25 |
| ACK | `schema_version`, `command_id`, `device_id`, `status` (accepted/executed/rejected/failed), `reason`, `ts` | FT-DOC-25 |
| Status | `schema_version`, `device_id`, `state` (online/offline), `ts` | FT-DOC-25 |
| Event | `schema_version`, `event_id`, `device_id`, `type`, `severity`, `ts`, `details` | FT-DOC-25 |

## 5. Connection lifecycle

1. Device connects to the broker with its device ID as username and its device secret as password.
2. Device subscribes to its `cmd` topic.
3. Device publishes a retained `status: online` message.
4. Device sets a last will message on the `status` topic with `state: offline` (retained, QoS 1). If the TCP link drops, the broker publishes the will.
5. The backend marks the device online on `status: online` and offline on `status: offline` or after a missed heartbeat timeout (FR-M02-02, FR-M12-04).
6. The simulator follows the same sequence, with its own device ID and secret, so tests exercise one path.

## 6. Telemetry path

```mermaid
sequenceDiagram
    participant FW as Device (ESP32 or simulator)
    participant BR as Mosquitto
    participant MQ as Backend MQTT client
    participant IN as Ingest service
    participant DB as SQLite
    participant ST as Live state
    participant WS as WebSocket
    participant UI as Dashboard / Twin
    FW->>BR: publish telemetry (msg_id, ts, source, sensors)
    BR->>MQ: deliver on telemetry topic
    MQ->>IN: validate schema and ranges
    alt valid
        IN->>DB: store record with source label
        IN->>ST: update device snapshot
        IN->>WS: telemetry.update
        WS->>UI: live update
    else invalid
        IN->>IN: reject and log (FR-M12-05)
    end
```

Figure FT-DOC-12-2: Telemetry path. Source: `diagrams/FT-DOC-12_Fig-2.mmd`.

Label rule: the `source` field is set by the sender (firmware = `measured`, simulator = `simulated`). The backend keeps it and shows it on every view (FR-M04-01, NFR-USE-02).

## 7. Command path with ACK and timeout

```mermaid
sequenceDiagram
    participant UI as Dashboard
    participant API as Backend API
    participant CM as Command service
    participant SF as Safety interlock
    participant BR as Mosquitto
    participant FW as Device
    participant WS as WebSocket
    UI->>API: POST command (move_forward)
    API->>CM: create command (state = pending)
    CM->>SF: check interlocks (E-stop, battery, obstacle, online)
    alt interlock blocks
        SF-->>CM: refused with reason
        CM-->>UI: command rejected (stopped_safety)
    else allowed
        CM->>BR: publish cmd (command_id, expires_at)
        CM->>WS: command.update (state = sent)
        WS-->>UI: show sent
        BR->>FW: deliver cmd
        FW->>FW: check interlocks and expiry, act
        FW->>BR: publish ack (command_id, status, ts)
        BR->>CM: deliver ack via MQTT client
        CM->>WS: command.update (state = acknowledged or rejected)
        WS-->>UI: show acknowledged or rejected
    end
    Note over CM,FW: If no ACK arrives before timeout, CM marks failed and publishes a stop command. Any ACK with an unknown or expired command_id is ignored and logged.
```

Figure FT-DOC-12-3: Command and ACK path. Source: `diagrams/FT-DOC-12_Fig-3.mmd`.

Rules:

1. A command state means: `pending` (created), `sent` (published), `acknowledged` (device confirmed), `rejected` (device or backend refused), `failed` (timeout or error), `stopped_safety` (stopped by an interlock or E-stop).
2. Only `acknowledged` proves the device replied. `sent` is never shown as done (FT-PM-02, Section 13).
3. Only one active movement command per device (FR-M06-02).
4. Commands carry `expires_at`. The device rejects an expired command; the backend ignores an ACK for an unknown or expired command.

## 8. Safety events and status

- Device safety events (`obstacle_stop`, `estop_active`, `estop_reset`, `low_battery_stop`, `tank_empty_stop`, `timeout_stop`, `fault`) go to the `event` topic.
- The backend records them in alerts and safety logs and pushes `safety.event` or `alert.update` over WebSocket (FR-M13-02, FR-M17-06).
- On reconnect after any stop, the device stays stopped until it gets an explicit new command. It never resumes on its own (FR-M17-05).

## 9. Failure modes and handling

| Failure | Detection | Handling |
|---|---|---|
| Broker not running | Backend connect error | Health shows down; reconnect with backoff; commands fail clearly |
| Wi-Fi loss at device | Broker last will + heartbeat timeout | Device marked offline; backend blocks commands; alert raised |
| Command message lost | No ACK before timeout | Command failed; stop command published |
| Duplicate telemetry (QoS 1 retry) | Same `msg_id` seen again | Deduplicate on `msg_id` and store once |
| Retained offline status from a previous session | Status arrives before device reconnects | Mark offline; change to online on next telemetry/heartbeat |
| Device sends unknown schema version | Validation in C-INGEST | Reject and log; do not store |
| Clock skew on device | `ts` far from server time | Store both device time and server receive time; flag large skew (FT-DOC-27) |
| Stale command after reconnect | `expires_at` passed | Device rejects; backend marks failed |

## 10. Simulator parity

The simulator (C-SIM) must use the same topic tree, same payload schema, same QoS and the same ACK behaviour as the planned firmware (FR-M18-01, NFR-COMP-03). It sets `source: simulated` and must never be able to set `measured`. It can inject faults (FR-M18-04). A change to the schema is made in FT-DOC-25/27 first and applied to both sender sides together.

## 11. Timing parameters (proposed, to be tuned)

| Parameter | Proposed value | Where set | Status |
|---|---|---|---|
| Telemetry interval | 2 s (demo default) | Device config / backend settings | To be verified |
| Heartbeat interval | 5 s | Device config | To be verified |
| Device offline timeout | 15 s | Backend settings | To be verified |
| Command timeout (vehicle) | 3 s | Backend settings | To be verified |
| Command timeout (pump) | 5 s | Backend settings | To be verified |
| Command expiry | 10 s | Command payload | To be verified |
| Alert cooldown | 60 s | Backend settings | To be verified |
| Stale sensor timeout | 30 s | Backend settings | To be verified |
| WebSocket reconnect backoff | 1, 2, 4, 8 s, max 30 s | Frontend | Proposed design |

These are design starting values. They are recorded here as proposed, tested in Batch 7 plans, and changed after measurement.

## 12. Security notes

TLS, certificate setup and broker hardening are designed in FT-DOC-46 (Batch 7). Baseline in scope: per-device MQTT username and secret, topic ACL, no anonymous access, secrets in an ignored env file, no command topic retained. For the local demo the broker binds to localhost; if the rover connects over Wi-Fi, the broker must be reachable on the local network with authentication on.

## 13. Traceability

| Requirement | Where addressed |
|---|---|
| FR-M12-01..07 | Topic tree, connection lifecycle, Sections 6–9 |
| FR-M02-02, FR-M02-05 | Section 5 |
| FR-M06-02, FR-M06-03, FR-M06-06 | Section 7 |
| FR-M17-01, FR-M17-04, FR-M17-05, FR-M17-06 | Section 8 |
| FR-M18-01, FR-M18-04 | Section 10 |
| NFR-REL-02, NFR-REL-03, NFR-COMP-03 | Sections 7, 9, 10 |
| NFR-SEC-04 | Section 12 |
| OBJ-13, SR-19, SR-21 | Source labels, command states, simulator parity |

## 14. Open items

| Ref | Item |
|---|---|
| DEC-003 | Broker host: local first, cloud optional |
| DEC-005 | Simulator approach |
| OQ-007 | Emergency stop sense input and event |
| FT-DOC-25/27 | Exact payload fields (Batch 4) |
| FT-DOC-46 | TLS and broker hardening (Batch 7) |
