# Communication Architecture

| Field | Value |
|---|---|
| Document ID | PLAN-ARCH-08 |
| Title | Communication Architecture |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-22 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created from the 02_System_Architecture structure request |
| 0.2.0 | 2026-12-22 | Developer | Replaced skeleton with full Batch 3 document: protocol matrix, MQTT topic tree, WebSocket events, timeouts, retry, duplicates, reconnection, security and failure behaviour |

## 1. Purpose

This document defines how FarmTwin components communicate: browser to backend, backend to SQLite, backend to MQTT broker, broker to ESP32, ESP32 to sensors and actuators, backend to AI service and backend to Digital Twin.

Exact topics, payload fields and WebSocket event names are fixed in Batch 4 (FT-DOC-25, FT-DOC-26, FT-DOC-27). This document gives the architecture, rules and failure behaviour. All parts are `Proposed design` unless marked `Approved baseline`.

## 2. Scope

In scope: communication links, protocols, message direction, message format baseline, validation, authentication, authorisation, acknowledgement, timeout, retry, duplicate handling, reconnection and failure behaviour for every path.

Out of scope: exact payload schemas, TLS certificate configuration detail, firmware code, hardware signal timing.

## 3. Design overview

### 3.1 Protocol matrix

| Link | Components | Protocol | Direction | Format | Auth | Authorisation | ACK |
|---|---|---|---|---|---|---|---|
| Browser to backend | `C-WEB`/`C-RC` ↔ `C-API` | HTTPS local (HTTP localhost in development) | Request/response | JSON; multipart for uploads | Bearer token | Role per route; object permission | HTTP response |
| Live updates to browser | `C-WS` ↔ `C-WEB`/`C-DT` | WebSocket `/ws` | Push (server → client) and subscribe (client → server) | JSON events | Token before subscription | Device permission per subscription | No app ACK; WebSocket frames |
| Backend to database | `C-DB` ↔ `C-SQLITE` | SQLAlchemy ORM over SQLite file | Read/write | ORM models, transactions | Process file access | Only `C-DB` | Transaction commit/rollback |
| Backend to MQTT broker | `C-MQTT` ↔ `C-BROKER` | MQTT v1 | Bidirectional | JSON payloads | Backend username/password | Broker ACL | MQTT PUBACK (QoS 1); device ACK separately |
| Broker to device | `C-BROKER` ↔ `C-FW` / `C-SIM` | MQTT v1 | Bidirectional | JSON payloads | Device username/secret | Broker ACL per device subtree | MQTT PUBACK; device ACK on `ack` topic |
| Device to sensor | `C-SENSE` → `C-FW` | Electrical signals | Input | ADC, GPIO, UART, I²C, pulse | Physical | None (input only) | None; read success/failure in firmware |
| Device to actuator | `C-FW` → `C-ACT` | PWM / digital GPIO; hardware power | Output | Electrical control signals | MQTT command auth; physical E-stop | Firmware interlocks; backend role/safety checks | Device ACK + reported state |
| Backend to AI | `C-AIREST` → `C-AISERV` | HTTP on localhost:8001 | Request/response | JSON; multipart image | `FT_AI_TOKEN` | Localhost only; `C-AIREST` is the only caller | HTTP response |
| Backend to Digital Twin | `C-WS` → `C-DT` | WebSocket `/ws` | Push | JSON events | Token before subscription | Device permission | No app ACK |
| Historical data | `C-DB` → `C-API` → `C-WEB`/`C-CH` | HTTP REST | Request/response | JSON; CSV export | Bearer token | Role and device permission | HTTP response |

### 3.2 Trust boundaries

| Boundary | Link | Control at boundary |
|---|---|---|
| TB-01 | Browser ↔ backend | TLS in production; token auth; role checks; validation; CORS; rate limits |
| TB-02 | Backend internal | Layered access; parameterised queries; transactions; constraints |
| TB-03 | Backend ↔ AI service | Localhost only; token; input/output validation; model registry checksum |
| TB-04 | Broker ↔ backend and devices | Per-device credentials; ACL; topic separation |
| TB-05 | Device ↔ physical world | Firmware command validation; interlocks; physical E-stop power cut |
| TB-06 | Development / supply chain | Ignored env file; secret scans; dependency audits |

Topology diagram: Figure FT-DOC-12-1 (`docs/diagrams/FT-DOC-12_Fig-1.mmd`). Telemetry path: Figure FT-DOC-12-2 (`docs/diagrams/FT-DOC-12_Fig-2.mmd`). Command and ACK path: Figure FT-DOC-12-3 (`docs/diagrams/FT-DOC-12_Fig-3.mmd`).

## 4. Component responsibilities

| Component | Communication responsibility | Must not |
|---|---|---|
| `C-WEB`/`C-RC` | REST calls, WebSocket connect and subscribe, upload requests, display connection state | Call MQTT directly; open SQLite; retry physical commands automatically |
| `C-API` | REST endpoints, request validation, role checks, error responses, WebSocket endpoint | Call `C-MQTT` directly; bypass `C-SVC` |
| `C-AUTH` | Verify token on REST and WebSocket; role check | Trust UI visibility as authorisation |
| `C-SVC` | Coordinate responses, transaction scope, domain rules | Block on network calls inside transaction where avoidable |
| `C-DB` | SQLAlchemy session and repository calls | Serve browser; contain business rules |
| `C-MQTT` | Subscribe/publish, topic identity check, reconnect with backoff | Block the event loop; accept unvalidated payloads into services |
| `C-INGEST` | Validate payload schema, required fields, ranges; dedupe; store; route to state/alert/irrigation | Change measured values |
| `C-CMD` | Build commands with `command_id` and `expires_at`; publish; track ACK/timeout | Publish twice; mark sent as acknowledged |
| `C-WS` | Authenticate, authorise subscription, broadcast events | Broadcast to an unauthorised client |
| `C-BROKER` | Authenticate clients, ACL, route, last will | Allow anonymous; retain command topic |
| `C-FW` | MQTT client, command validation, actuator control, ACK, events, interlocks | Depend on backend for safety; auto-resume |
| `C-AIREST` | AI HTTP client with token and timeout; response schema validation | Let AI write DB; create actuator commands from AI output |
| `C-AISERV` | Local HTTP API on 8001; model load; abstain logic | Accept non-local callers; write DB |
| `C-OBS` | Log connection events, failures, audit events; health status | Log secrets |

## 5. Technical decisions

| Decision | Choice | Status |
|---|---|---|
| Browser API | FastAPI REST over HTTP(S) with JSON | Approved baseline (FastAPI) |
| Real-time UI | FastAPI native WebSocket `/ws` | Pending decision (DEC-006) |
| MQTT broker | Eclipse Mosquitto, localhost:1883 in development; LAN with auth for hardware tests | Pending decision (DEC-003) |
| MQTT client | Paho-MQTT in a background thread | Approved baseline (ADR-001) |
| Frontend serving origin | Next.js server on 3000 or static export served by FastAPI on 8000 | Pending decision (DEC-008) |
| AI service link | Local HTTP on localhost:8001 with `FT_AI_TOKEN` | Pending decision (DEC-009) |
| Topic version | `farmtwin/v1/{device_id}/{telemetry,status,ack,event,cmd}` | Proposed design; fixed in Batch 4 |
| Command topic | Not retained | Proposed design (SEC-310) |
| Status topic | Retained online/offline; offline via last will | Proposed design |
| Physical command retry | None; timeout fails command and publishes stop | Proposed design (SEC-315) |
| Simulator | Same topics, schema, QoS and ACK flow as firmware | Pending decision (DEC-005) |

## 6. Dependencies

| Link | Depends on |
|---|---|
| Browser ↔ backend | DEC-008 (origin/port and CORS), DEC-006 (WebSocket), DEC-007 (token model), TLS config in production |
| Backend ↔ SQLite | `FT_DB_URL`, SQLAlchemy session, SQLite pragmas, migrations |
| Backend ↔ broker | `FT_MQTT_HOST`, `FT_MQTT_PORT`, `FT_MQTT_USER`, `FT_MQTT_PASSWORD`, broker ACL file |
| Broker ↔ device | Device ID and secret; broker password file and ACL; Wi-Fi/hotspot; optional TLS (SEC-313) |
| Device ↔ sensor/actuator | Provisional hardware interfaces; pin map and E-stop wiring (Batch 5) |
| Backend ↔ AI | `FT_AI_URL`, `FT_AI_TOKEN`; AI service running on localhost:8001 (DEC-009) |
| Backend ↔ Digital Twin | WebSocket `/ws`, `C-STATE` events, `NEXT_PUBLIC_WS_URL` |
| Historical data | Indexed telemetry tables, API query parameters, export role check |

## 7. Interfaces

| Interface | Endpoint or mechanism (proposed baseline) | Purpose |
|---|---|---|
| I-REST | `/api/...` routes per module (Batch 4: FT-DOC-24) | All user actions and reads |
| I-WS | `/ws` | Live state and events |
| I-MQTT | `farmtwin/v1/{device_id}/{topic}` | Device telemetry, status, ACK, events, commands |
| I-DB | SQLAlchemy session | Persistence |
| I-AI | `http://localhost:8001/v1/...` | disease, pest, deficiency, fertilizer, advisory |
| I-FILES | Protected filesystem path | Uploaded images, model and KB files |
| I-SENSOR | ADC, GPIO, UART, I²C, pulse | Sensor input |
| I-ACTUATOR | PWM, GPIO, hardware power path | Motor and pump control, E-stop |
| I-HEALTH | `GET /health` | Database, broker and AI availability |

## 8. Data flow

### 8.1 MQTT topic tree (baseline for Batch 4)

| Topic | Direction | Purpose | QoS (proposed) | Retained |
|---|---|---|---|---|
| `farmtwin/v1/{device_id}/telemetry` | Device → backend | Sensor snapshot with source label | 0 (1 if loss seen) | No |
| `farmtwin/v1/{device_id}/status` | Device → backend | Online/offline state; offline via last will | 1 | Yes |
| `farmtwin/v1/{device_id}/ack` | Device → backend | Command acknowledgement | 1 | No |
| `farmtwin/v1/{device_id}/event` | Device → backend | Safety and fault events | 1 | No |
| `farmtwin/v1/{device_id}/cmd` | Backend → device | Commands with command ID and expiry | 1 | No |

Rules: one `{device_id}` subtree per device, enforced by broker ACL; topic version `v1` matches payload `schema_version`; a schema change makes a new version; the command topic is never retained.

### 8.2 Message types (baseline)

| Type | Key fields | Producer | Consumer |
|---|---|---|---|
| Telemetry | `schema_version`, `msg_id`, `device_id`, `ts`, `source` (`measured`/`simulated`), `sensors` | `C-FW` or `C-SIM` | `C-MQTT` → `C-INGEST` |
| Command | `schema_version`, `command_id`, `device_id`, `type`, `params`, `issued_at`, `expires_at` | `C-CMD` | `C-FW` |
| ACK | `schema_version`, `command_id`, `device_id`, `status` (`accepted`/`executed`/`rejected`/`failed`), `reason`, `ts` | `C-FW` or `C-SIM` | `C-MQTT` → `C-CMD` |
| Status | `schema_version`, `device_id`, `state` (`online`/`offline`), `ts` | `C-FW` or `C-SIM`; last will by broker | `C-MQTT` → `C-STATE` |
| Event | `schema_version`, `event_id`, `device_id`, `type`, `severity`, `ts`, `details` | `C-FW` | `C-MQTT` → `C-SAFE`/`C-ALERT` |

### 8.3 Connection lifecycle (device or simulator)

1. Device connects to the broker with its device ID as username and its device secret as password.
2. Device subscribes to its own `cmd` topic.
3. Device publishes a retained `status: online` message.
4. Device sets a last will on the `status` topic: `state: offline`, retained, QoS 1.
5. Backend marks device online on `status: online` and offline on `status: offline` or after a missed heartbeat timeout (FR-M02-02, FR-M12-04).
6. Simulator follows the same sequence with its own device ID and secret.

### 8.4 Telemetry path

Device/`C-SIM` → `C-BROKER` → `C-MQTT` → `C-INGEST` (validate schema, ranges, deduplicate) → `C-DB` (store with source label and both timestamps) + `C-STATE` (snapshot) → `C-ALERT` and `C-IRR` if rules apply → `C-WS` `telemetry.update` → `C-WEB`/`C-DT`. Invalid message: reject and log; no store, no retry. Duplicate `msg_id`: ignore.

### 8.5 Command path with ACK and timeout

`C-WEB` → `C-API` → `C-CMD` create (`pending`) → `C-DOM` checks (role, one active movement command, E-stop, device online, battery, obstacle, tank, expiry, replay) → publish `cmd` with `command_id` and `expires_at` → state `sent` → `C-FW` validates (source, syntax, type, parameters, device ID, expiry, replay, interlocks) → acts or rejects → publishes ACK → `C-CMD` updates state (`acknowledged`/`rejected`/`failed`) → `C-WS` `command.update` → `C-WEB`. No ACK before timeout: state `failed`, publish stop command, alert if required. Duplicate or late ACK: ignore and log. Only one active movement command per device.

### 8.6 WebSocket events (baseline for Batch 4)

| Event | Trigger | Payload content | Recipients |
|---|---|---|---|
| `telemetry.update` | Valid telemetry stored and snapshot updated | Device ID, values with unit, timestamp, source label | Clients with device permission |
| `device.status` | Online/offline change | Device ID, state, last seen, source | Clients with device permission |
| `command.update` | Command state change | Command ID, device ID, type, state, reason | Clients with device permission |
| `alert.update` | Alert created, acknowledged or cleared | Alert ID, type, severity, state, timestamps | Clients with device permission |
| `safety.event` | Safety or fault event from device | Event ID, device ID, type, severity, timestamp | Clients with device permission |
| `ai.result` | AI result stored | Result ID, task, device ID, confidence, abstain, model version | Clients with device permission |

Rules: WebSocket requires a valid token before subscription; origin is checked; client subscribes only to a permitted device; message size and count are limited (SEC-333); live state comes only from server events (SEC-342).

### 8.7 Timing parameters (proposed, `To be verified`)

| Parameter | Proposed value | Where set |
|---|---|---|
| Telemetry interval | 2 s (demo default) | Device config / backend settings |
| Heartbeat interval | 5 s | Device config |
| Device offline timeout | 15 s | Backend settings |
| Command timeout (vehicle) | 3 s | Backend settings |
| Command timeout (pump) | 5 s | Backend settings |
| Command expiry | 10 s | Command payload |
| Alert cooldown | 60 s | Backend settings |
| Stale sensor timeout | 30 s | Backend settings |
| WebSocket reconnect backoff | 1, 2, 4, 8 s, max 30 s | Frontend |
| HTTP request timeout | `To be verified` | Frontend and backend |
| AI request timeout | `To be verified` | `C-AIREST` |

These are design starting values. They are tuned by test (Batch 7). No latency value is guaranteed.

## 9. Security considerations

| Path | Controls | Status |
|---|---|---|
| Browser ↔ backend | Token auth, role checks, validation, CORS restriction, rate limits, safe errors (SEC-303, SEC-326, SEC-331, SEC-332, SEC-334) | Proposed design |
| WebSocket | Token before subscribe, origin check, device permission, limits (SEC-333) | Proposed design |
| Backend ↔ broker | Per-device/backend credentials, anonymous disabled, ACL, non-retained command topic (SEC-308..310, SEC-314) | Proposed design |
| Broker ↔ device | Per-device credentials, ACL, TLS where supported (SEC-308, SEC-309, SEC-313, SEC-316) | Proposed design; TLS `To be verified` |
| Command path | Replay protection, single-use `command_id`, expiry, one active movement command (SEC-312) | Proposed design |
| Device safety link | Deadman timeout, no auto-resume, local interlocks (SEC-315, SEC-319..322) | Approved baseline rule; hardware `To be verified` |
| Backend ↔ AI | Localhost only, token, input/output validation, model registry checksum (SEC-335..339) | Proposed design |
| Files | Upload type/size/name checks, protected storage (SEC-335, SEC-341) | Proposed design |
| Secrets | Ignored env file and broker password file; no secrets in frontend or logs (SEC-314, SEC-355, SEC-352) | Proposed design |

## 10. Error and failure handling

| Failure | Detection | Handling |
|---|---|---|
| Broker not running | Backend connect error | Health shows down; reconnect with backoff; commands fail clearly |
| Wi-Fi loss at device | Broker last will + heartbeat timeout | Device marked offline; backend blocks commands; alert raised |
| Command message lost | No ACK before timeout | Command `failed`; stop command published; alert if required |
| Duplicate telemetry | Same `msg_id` | Deduplicate; store once |
| Retained offline status from previous session | Status arrives before reconnect | Mark offline; online on next telemetry/heartbeat |
| Unknown schema version | `C-INGEST` validation | Reject and log; do not store |
| Device clock skew | `ts` far from server time | Store both device time and server receive time; flag large skew |
| Stale command after reconnect | `expires_at` passed | Device rejects; backend marks failed |
| WebSocket disconnect | Server/client detection | Client reconnects with backoff and re-subscribes; shows reconnecting state |
| AI service down | `C-AIREST` HTTP error | 503 with clear message; no partial result stored |
| Publish failure | Paho error | Command state `failed`; event logged |
| Unknown or expired ACK | `C-CMD` check | Ignore and log |
| Unsafe automatic retry | Design rule | Not present. Physical commands are never retried automatically |

## 11. Limitations

1. Payload schemas, exact topics and WebSocket event names are fixed in Batch 4; this document gives the baseline.
2. Timing values are starting values and `To be verified`.
3. TLS on LAN and secure boot support on the ESP32 are `To be verified` (SEC-313, SEC-323). Localhost development is a recorded limited exception.
4. No offline command queue exists. Offline commands fail and the device stops safely.
5. WebSocket reliability depends on the local network; no guaranteed delivery latency is claimed.
6. The simulator does not prove real radio or Wi-Fi behaviour.
7. MQTT QoS 0 telemetry can lose messages; this is accepted and tested; telemetry loss shows as stale or missing values.
8. No OTA path exists (EXC-13).

## 12. Design assumptions

| Assumption | Basis |
|---|---|
| Local Mosquitto is sufficient for one rover and one simulator device | DEC-003 recommendation; scope |
| Simulator uses the same topic schema and QoS as firmware | ASM-004, FR-M18-01 |
| One backend process runs the MQTT client thread and WebSocket manager | AR-04 |
| Broker is reachable on localhost in development and on LAN with authentication in hardware tests | FT-DOC-12, Section 12 |
| Device clock can be wrong; server receive time is always stored | FT-DOC-12, Section 9 |

## 13. Acceptance criteria

| ID | Criterion | Verification |
|---|---|---|
| AC-COMM-01 | Every required link has protocol, format, auth, authz, ACK, timeout, retry, duplicates, reconnection and failure behaviour defined | Document review |
| AC-COMM-02 | Topic tree matches FT-DOC-12 baseline and Batch 4 will fix exact payloads | Cross-check |
| AC-COMM-03 | Command topic is not retained; status topic uses last will; command state changes only on publish, ACK, timeout or safety stop | Design review; Batch 7 tests |
| AC-COMM-04 | Command path shows backend role/safety checks and firmware validation | Review against SEC-312, SEC-318, SEC-345 |
| AC-COMM-05 | No unsafe automatic retry of physical commands | Review |
| AC-COMM-06 | Security controls are cited; TLS and secure boot marked `To be verified` where applicable | Security review |
| AC-COMM-07 | Simulated and measured labels are fixed by sender and never changed by the browser | Review against SEC-343 |

## 14. References

| Reference | Path |
|---|---|
| System architecture overview | `02_System_Architecture/01_System_Architecture_Overview.md` |
| High-level architecture | `02_System_Architecture/02_High_Level_Architecture.md` |
| Low-level architecture | `02_System_Architecture/03_Low_Level_Architecture.md` |
| Data flow architecture | `02_System_Architecture/07_Data_Flow_Architecture.md` |
| Deployment architecture | `02_System_Architecture/09_Deployment_Architecture.md` |
| Source IoT communication | `docs/03_System_Architecture/FT-DOC-12_IoT_Communication_Architecture.md` |
| Source deployment | `docs/03_System_Architecture/FT-DOC-20_Deployment_Architecture.md` |
| MQTT and ESP32 security | `docs/15_Security_and_Privacy/08_MQTT_AND_ESP32_SECURITY.md` |
| API and WebSocket security | `docs/15_Security_and_Privacy/07_API_AND_WEBSOCKET_SECURITY.md` |
| Threat model | `docs/15_Security_and_Privacy/04_THREAT_MODEL.md` |
| Security architecture | `docs/15_Security_and_Privacy/05_SECURITY_ARCHITECTURE.md` |

## 15. Status

`Draft – for review`. No part is `Implemented` or `Tested`.
