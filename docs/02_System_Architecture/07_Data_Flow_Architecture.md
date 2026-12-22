# Data Flow Architecture

| Field | Value |
|---|---|
| Document ID | PLAN-ARCH-07 |
| Title | Data Flow Architecture |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-22 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created from the 02_System_Architecture structure request |
| 0.2.0 | 2026-12-22 | Developer | Replaced skeleton with full Batch 3 document: nine required flows, data classes, validation, authentication, ACK, timeout, retry, duplicate, reconnection and failure behaviour |

## 1. Purpose

This document defines how data moves through FarmTwin. It covers the nine required data paths and states, for each path, the message direction, format, validation responsibility, authentication, authorisation, acknowledgement, timeout, retry behaviour, duplicate handling, reconnection and failure behaviour.

Exact payload fields, API paths and MQTT topics are fixed in Batch 4 (FT-DOC-24..27). This document gives the architecture rules. All items are `Proposed design` unless marked `Approved baseline`.

## 2. Scope

In scope:

- Browser to backend; backend to SQLite; backend to MQTT broker; broker to ESP32; ESP32 to sensor; ESP32 to actuator; backend to AI service; backend to Digital Twin delivery; historical telemetry.
- Data classes: measured telemetry, simulated telemetry, user commands, device acknowledgements, estimated values and verified physical state.
- Failure, retry, duplicate and reconnection behaviour per path.

Out of scope: exact JSON schemas, database table schemas and detailed AI response fields (later batches), hardware signal timing (Batch 5).

## 3. Design overview

### 3.1 End-to-end data flow

```mermaid
flowchart LR
    S["C-SENSE sensors"] -->|"raw measurements"| FW["C-FW ESP32 firmware"]
    FW -->|"validated actuator control"| A["C-ACT actuators"]
    EST["C-ACT emergency stop (hardware power cut)"] -.->|"reported state / event"| FW
    FW <-->|"MQTT: telemetry, status, ACK, events / commands"| BR["C-BROKER Mosquitto"]
    BR <-->|"MQTT"| MQ["C-MQTT Paho client"]
    MQ -->|"validated payloads"| SVC["C-SVC services + C-DOM rules"]
    SVC <-->|"ORM reads/writes"| DB["C-DB SQLAlchemy"]
    DB <-->|"SQLite transactions"| SQL[("C-SQLITE FarmTwin.db")]
    SVC -->|"state, alerts, command events"| WS["C-WS WebSocket"]
    WS -->|"live events"| WEB["C-WEB + C-RC panels"]
    WS -->|"live events"| DT["C-DT Three.js Digital Twin"]
    WEB -->|"REST: user command, upload, settings, history request"| API["C-API FastAPI routers"]
    API --> SVC
    API -->|"AI request"| AR["C-AIREST bridge"]
    AR -->|"HTTP localhost:8001"| AI["C-AISERV, C-FERT, C-KB, C-MODELS"]
    AI -->|"confidence, abstain, advice"| AR
    AR --> SVC
    API -->|"history, reports, AI results"| WEB
    WEB --> MAP["C-MAP / C-CH views"]
```

Figure PLAN-ARCH-07-1: End-to-end data flow. Source: `docs/diagrams/PLAN-ARCH-07_Fig-1.mmd`.

For the data-flow decomposition see `docs/diagrams/FT-DOC-15_Fig-1..6.mmd` (Figures FT-DOC-15-1 to FT-DOC-15-6).

### 3.2 Data classes

| Class | Definition | Who sets it | How it is shown | Must not be called |
|---|---|---|---|---|
| Measured telemetry | Sensor value read by the physical rover firmware | `C-FW` (`source: measured`) | With timestamp, unit and `measured` label | Estimated or simulated |
| Simulated telemetry | Value produced by the simulator | `C-SIM` (`source: simulated`) | With timestamp, unit and `simulated` label | Measured |
| User command | A request from an authenticated user to change movement, pump, mode or settings | Backend after auth and validation | State `pending`, `sent`, `acknowledged`, `rejected`, `failed` or `stopped_safety` | Completed until ACK |
| Device acknowledgement | Device reply to a command | `C-FW` or `C-SIM` | Shows the ACK state and reason | Proof of final physical state beyond reported status |
| Estimated value | Rule result, threshold decision, volume estimate or AI output | `C-DOM`, `C-IRR`, `C-AISERV`, `C-FERT` | With basis, confidence and limitation text where applicable | Measurement |
| Verified physical state | State reported by the device (online, pump reported on/off, GPS fix, E-stop state) | Device report or hardware E-stop | Timestamp and source | Command request |

Rules:

1. A command and its ACK are evidence of a request and a device reply, not a position (FT-DOC-09, Section 7).
2. Position comes only from GPS and is shown with accuracy. No precise rover positioning is claimed.
3. Simulated mode cannot silently control the physical rover (SEC-344).
4. The backend never edits a measured value; it stores the source label and both timestamps.

## 4. Component responsibilities

| Path | Data owner / producer | Validation owner | Consumer |
|---|---|---|---|
| Browser → backend | Browser (`C-WEB`/`C-RC`) | `C-API` (schema) and `C-AUTH` (token, role); `C-DOM` (rules) | `C-SVC` services |
| Backend → SQLite | `C-SVC` through `C-DB` | `C-DB` and SQLite constraints | `C-DB` queries and API |
| Backend → MQTT broker | `C-CMD` / `C-MQTT` | `C-DOM` safety and replay rules; broker ACL | Broker and device |
| Broker → ESP32 | Backend publishes commands; broker routes | Broker ACL; `C-FW` validates every command | `C-FW` |
| ESP32 → sensor | Physical world | `C-FW` reads and range-checks values | `C-FW` telemetry |
| ESP32 → actuator | `C-FW` command validation and interlocks | `C-FW` and hardware E-stop/power path | Motor/pump; reported state |
| Backend → AI service | `C-AIREST` | `C-AIREST` input and output schema | `C-AIREST` |
| Backend → Digital Twin | `C-STATE`/`C-WS` events | `C-WS` auth and `C-STATE` snapshot | `C-DT` (browser) |
| Historical telemetry | `C-SQLITE` | `C-API` query parameters and role checks | `C-WEB`, `C-CH`, exports |

## 5. Technical decisions

| Decision | Choice | Status |
|---|---|---|
| Device telemetry path | One MQTT schema for firmware and simulator | Proposed design (ASM-004, DEC-005 pending) |
| Live UI updates | WebSocket `/ws` | Pending decision (DEC-006) |
| Command topic | Not retained; commands carry `command_id` and `expires_at` | Proposed design |
| Status topic | Retained online/offline with last will | Proposed design |
| Duplicate handling | Telemetry dedupe by `msg_id`; single-use `command_id`; late ACK ignored | Proposed design (SEC-312, SEC-329) |
| Retry of physical commands | No automatic retry. A timeout fails the command and publishes a stop command | Proposed design (SEC-315) |
| AI inference | Local service on localhost:8001, called only by `C-AIREST` | Pending decision (DEC-009) |
| File reference | Image/model file in `C-FILES`; metadata and references in `C-SQLITE` | Approved baseline (ADR-001) |
| Timestamps | UTC; store device time and server receive time | Proposed design |

## 6. Dependencies

| Flow | Depends on |
|---|---|
| Browser → backend | Backend API and WebSocket; token service; CORS configuration; DEC-008 serving origin |
| Backend → SQLite | SQLite file and SQLAlchemy session; migrations; backup before migration |
| Backend → MQTT broker | Mosquitto running; backend broker credentials; ACL file |
| Broker → ESP32 | Rover Wi-Fi/hotspot; per-device credential; firmware MQTT client; DEC-003 broker host |
| ESP32 → sensor | Sensor wiring and power; ADC/GPIO/UART/I2C interfaces; calibration (Batch 5) |
| ESP32 → actuator | Motor/pump drivers; E-stop power path; interlocks; pin map (Batch 5) |
| Backend → AI service | Local AI process; model files; KB files; `FT_AI_TOKEN` |
| Backend → Digital Twin | WebSocket; shared store; `C-STATE` events; browser WebGL |
| Historical telemetry | Stored records; indexes; retention policy; export role check |

## 7. Interfaces

| Flow | Interface | Format |
|---|---|---|
| Browser → backend | I-REST and I-WS | JSON over HTTP(S) and WebSocket |
| Backend → SQLite | I-DB | SQLAlchemy ORM transactions |
| Backend → MQTT broker | I-MQTT | MQTT publish/subscribe, JSON payloads |
| Broker → ESP32 | I-MQTT | MQTT publish/subscribe, JSON payloads |
| ESP32 → sensor | I-SENSOR | Electrical signals: ADC, GPIO, UART, I²C, pulse |
| ESP32 → actuator | I-ACTUATOR | PWM, direction GPIO, digital pump switch; hardware power path |
| Backend → AI service | I-AI | JSON or multipart over HTTP localhost:8001 |
| Backend → Digital Twin | I-WS | JSON events over WebSocket `/ws` |
| Historical telemetry | I-REST | JSON query and export response with source labels |

## 8. Data flow (flow specifications)

### 8.1 Browser to backend

| Attribute | Rule |
|---|---|
| Direction | Request from browser → backend; response and events backend → browser |
| Format | JSON over HTTP REST; JSON events over WebSocket `/ws`; multipart for image upload |
| Validation responsibility | `C-API` Pydantic schemas (type, length, range, enum); `C-AUTH` token; `C-DOM` rules; file checks for uploads |
| Authentication | Bearer access token except login and health; WebSocket token before subscription |
| Authorisation | Role check on every route and WebSocket subscription; object-level check for device, alert, result and report; default deny |
| Acknowledgement | HTTP response status and body; command state changes reported later by WebSocket event |
| Timeout | Client request timeout (proposed); WebSocket reconnect backoff 1, 2, 4, 8 s, max 30 s |
| Retry behaviour | Safe idempotent GET may be retried by the client; command POST is not auto-retried by the frontend. No unsafe automatic retry of physical commands |
| Duplicate handling | Command requests rely on server-side replay checks (`command_id`, single active movement command); duplicate submits while a movement command is active are refused |
| Reconnection | WebSocket reconnects and re-subscribes to the permitted device; REST uses new request |
| Failure behaviour | 401/403/404/422/5xx with clear plain message and no internal detail; UI shows error state; invalid input causes no state change |

### 8.2 Backend to SQLite

| Attribute | Rule |
|---|---|
| Direction | Read and write from `C-DB` to `C-SQLITE`; only the backend process opens the file |
| Format | SQLAlchemy ORM over SQLite file `FarmTwin.db`; SQLite pragmas `foreign_keys=ON`, WAL and busy timeout where suitable |
| Validation responsibility | `C-DB` repositories and SQLite constraints (primary keys, foreign keys, unique, not-null, checks); service validates before calling |
| Authentication | Process-level file access only; no network access; browser, AI service and firmware have no access |
| Authorisation | Layer rule: only `C-DB`; repository access per table group; no direct browser access |
| Acknowledgement | Transaction commit or rollback; commit confirmation from SQLite |
| Timeout | Busy timeout for lock waits (value `To be verified`); request/database operation timeout proposed |
| Retry behaviour | No automatic retry of a failed write transaction; caller decides after rollback. Reads may be retried once on transient busy error |
| Duplicate handling | Unique constraints on `command_id`, device ID and `msg_id` per device prevent duplicates |
| Reconnection | Session per request/message; reconnect on next session creation if file was locked (single-writer design) |
| Failure behaviour | Roll back transaction; log detail; return generic error to caller; no partial write; database file and backups protected |

### 8.3 Backend to MQTT broker

| Attribute | Rule |
|---|---|
| Direction | Bidirectional: backend subscribes to telemetry, status, ACK and event topics; publishes commands to `.../{device_id}/cmd` |
| Format | MQTT v1 topic tree with JSON payloads; `schema_version` in payload; QoS 0 or 1 per topic baseline (FT-DOC-12) |
| Validation responsibility | `C-MQTT` checks topic identity; `C-INGEST` validates schema and ranges; `C-CMD` builds only allowed command types |
| Authentication | Backend broker username and password from ignored env file; anonymous access disabled |
| Authorisation | Broker ACL: backend reads all device subtrees and writes all command topics; devices limited to own subtree |
| Acknowledgement | MQTT QoS 1 PUBACK for delivery; application ACK comes later from the device on the `ack` topic |
| Timeout | Command publish timeout and ACK timeout from settings (proposed values; `To be verified`) |
| Retry behaviour | Paho reconnect with backoff; a failed command publish marks the command `failed`. No automatic resend of a physical command |
| Duplicate handling | Telemetry `msg_id` dedupe; single-use `command_id`; duplicate ACK ignored |
| Reconnection | MQTT client reconnects with backoff; re-subscribes; health reports broker state; commands blocked while disconnected |
| Failure behaviour | Broker down → health degraded, commands fail with clear reason; backend keeps running; no queue of stale commands |

### 8.4 MQTT broker to ESP32

| Attribute | Rule |
|---|---|
| Direction | Bidirectional: device publishes telemetry, status, ACK and events; subscribes to its own command topic |
| Format | Same MQTT v1 topic tree and JSON schema as the simulator; status topic retained; command topic not retained |
| Validation responsibility | Broker ACL; `C-FW` validates every command (source topic, syntax, type, parameters, device ID, expiry, replay, interlocks) |
| Authentication | Per-device MQTT username and secret; anonymous disabled; TLS where supported (`To be verified`) |
| Authorisation | ACL: device writes/reads only its own `{device_id}` subtree; backend account is the only command publisher |
| Acknowledgement | Device publishes ACK (`accepted`, `executed`, `rejected`, `failed`, `reason`, `ts`); status topic retained online/offline |
| Timeout | Command `expires_at`; deadman timeout on device when no valid heartbeat/command; offline timeout on backend (proposed, `To be verified`) |
| Retry behaviour | No automatic command retry; after link loss or timeout the device stays stopped until reset and explicit new command |
| Duplicate handling | `command_id` single use; recent IDs stored and repeats rejected; duplicate telemetry deduped by backend |
| Reconnection | Device reconnects with own credential; publishes retained online status; subscribes own command topic; commands received while offline are not queued |
| Failure behaviour | Link loss → broker last will publishes offline status; device stops actuators on deadman timeout; backend marks offline and blocks commands |

**Simulator parity:** `C-SIM` uses the same topics, schema, QoS and ACK behaviour, sets `source: simulated`, and cannot publish to the rover topic (`SEC-344`).

### 8.5 ESP32 to sensor

| Attribute | Rule |
|---|---|
| Direction | Sensor → ESP32 (input only; except module control lines where needed) |
| Format | Electrical signals: analog voltage (ADC), single-wire digital (DHT22), UART (GPS), pulse (flow), GPIO (rain, obstacle echo via level shift) |
| Validation responsibility | `C-FW` reads values, checks physical ranges and flags sensor faults; calibration per FT-DOC-34 |
| Authentication | Physical connection only; no network authentication on the sensor wire |
| Authorisation | No user authorisation; sensor data is input only |
| Acknowledgement | Sensor does not acknowledge; firmware records read success or failure |
| Timeout | Read interval per sensor (proposed); missing or invalid read marked as fault or stale |
| Retry behaviour | Firmware read retry (limited) with last-good handling; invalid values are not published as measured |
| Duplicate handling | Reading scheduled once per interval; duplicate handling by message `msg_id` on ingest |
| Reconnection | Sensor reconnect not applicable; after reboot firmware re-initialises sensors |
| Failure behaviour | Sensor fault raises device event where possible; value marked invalid or stale; no fabricated value. All interface types and voltages are `To be verified` (FT-DOC-10, Batch 5) |

### 8.6 ESP32 to actuator

| Attribute | Rule |
|---|---|
| Direction | ESP32 → actuator driver → motor or pump; E-stop in actuator power path |
| Format | PWM and direction GPIO for motor drivers; digital ON/OFF for pump driver; hardware power cut by latching E-stop |
| Validation responsibility | `C-FW`: command type allowlist, speed cap, pump max run time, direction, interlocks (E-stop, battery, obstacle, tank, timeout); hardware E-stop independent of firmware |
| Authentication | MQTT command authentication at broker and device (own topic, backend account only) |
| Authorisation | Backend role check and safety checks before publish; firmware checks again; E-stop physical |
| Acknowledgement | Firmware publishes ACK for command result; reported actuator state is in telemetry (command "on" is not proof) |
| Timeout | Deadman timeout stops actuators when no valid heartbeat/command; pump max run time hard limit |
| Retry behaviour | No automatic retry or auto-resume. Stop is the safe state. Resume needs on-site reset and explicit command |
| Duplicate handling | Single-use `command_id`; one active movement command |
| Reconnection | Not applicable to actuator; after backend or link recovery the actuator stays stopped |
| Failure behaviour | Obstacle, low battery, tank empty, timeout or E-stop → stop actuators locally; fault event published when link exists; no chemical actuator exists |

### 8.7 Backend to AI service

| Attribute | Rule |
|---|---|
| Direction | Request from `C-AIREST` → `C-AISERV`; response from AI service → `C-AIREST` |
| Format | JSON or multipart over HTTP on localhost:8001; image file reference and structured fields; response contains label/detections, confidence, abstain, reason, model name and version, limitation text |
| Validation responsibility | `C-AIREST` checks file type by content, extension allowlist, size, required fields, task type; validates response schema; AI service validates input again |
| Authentication | Local loopback only; `FT_AI_TOKEN` header; AI service binds to localhost |
| Authorisation | `C-AIREST` is the only caller; authentication of the end user already done by `C-API`/`C-AUTH`; the AI service does not accept browser callers |
| Acknowledgement | HTTP response status and body; stored result and `ai.result` event created by `C-AIREST` |
| Timeout | AI request timeout (proposed; `To be verified`); no partial result stored on timeout |
| Retry behaviour | No automatic retry that could duplicate stored results; the user can retry the request |
| Duplicate handling | Each request creates one result record; store request ID to prevent duplicate store on retry |
| Reconnection | Stateless HTTP; next request reconnects |
| Failure behaviour | AI service down or error → 503 to caller with clear message; abstain is a valid result, not an error; AI never writes DB and never creates actuator commands |

### 8.8 Backend to Digital Twin data delivery

| Attribute | Rule |
|---|---|
| Direction | Backend `C-WS` → browser `C-DT` (push); browser only subscribes/reads |
| Format | JSON events (`telemetry.update`, `command.update`, `safety.event`, `alert.update`, `ai.result`) with device ID, source label and UTC timestamp |
| Validation responsibility | `C-WS` checks token and subscription permission; `C-STATE` holds validated snapshot; `C-DT` renders only known fields from server events |
| Authentication | WebSocket token before subscription; origin check |
| Authorisation | Client can subscribe only to devices permitted for its role and device access |
| Acknowledgement | No application ACK required for UI updates; WebSocket control frames; command ACK remains a device responsibility |
| Timeout | WebSocket send timeout and heartbeat; client reconnect backoff 1, 2, 4, 8 s, max 30 s |
| Retry behaviour | Client reconnects and re-subscribes; server resends a current snapshot on subscription; no client-side state write |
| Duplicate handling | Events carry IDs/timestamps; store replaces snapshot; duplicate events idempotent |
| Reconnection | Client reconnects and re-subscribes; shows reconnecting state until success |
| Failure behaviour | Disconnect → "reconnecting" indicator; no state is computed by `C-DT`; stale values shown as stale; Twin never sets device state (`SEC-342`) |

### 8.9 Historical telemetry flow

| Attribute | Rule |
|---|---|
| Direction | `C-SQLITE` → `C-DB` → `C-SVC`/`C-API` → `C-WEB`/`C-CH`; export file download to user |
| Format | Stored telemetry rows with source label, device timestamp and receive time; JSON query response; CSV export with source and UTC timestamps |
| Validation responsibility | API validates query parameters (device ID, time range, page size); role and object access checked; export includes source label (DF-09) |
| Authentication | Bearer token required |
| Authorisation | Role check; device and object permission (`SEC-327`); GPS track access restricted (`SEC-347`) |
| Acknowledgement | HTTP response; export download response |
| Timeout | Query timeout (proposed, `To be verified`); large range requires paging |
| Retry behaviour | Idempotent GET or export request may be retried by the client |
| Duplicate handling | Read-only queries; no writes |
| Reconnection | New request; no persistent connection |
| Failure behaviour | Error response without internals; if retention archived data, response states that the range is unavailable; WAL and indexes affect query speed (`To be verified`) |

## 9. Security considerations

| Path | Main controls | Status |
|---|---|---|
| Browser → backend | SEC-302, SEC-303, SEC-326, SEC-327, SEC-331, SEC-332, SEC-333, SEC-334 | Proposed design |
| Backend → SQLite | SEC-325, SEC-328, SEC-330, SEC-358, SEC-361..363 | Proposed design |
| Backend → MQTT | SEC-308..312, SEC-314, SEC-355 | Proposed design; TLS SEC-313 `To be verified` |
| Broker → ESP32 | SEC-308, SEC-309, SEC-316..322 | Proposed design; secure boot SEC-323 `To be verified` |
| ESP32 → sensor | SEC-319, HR-01 (3.3V pin rule) | Approved baseline rule; hardware `To be verified` |
| ESP32 → actuator | SEC-315, SEC-319..322, HR-02, HR-08 | Approved baseline rule; hardware `To be verified` |
| Backend → AI | SEC-335..341 | Proposed design |
| Backend → Digital Twin | SEC-336, SEC-342..345 | Proposed design |
| Historical telemetry | SEC-327, SEC-347, SEC-349, SEC-363 | Proposed design |

No control is marked `Implemented` or `Verified`. Baseline SEC-001..SEC-300 mapping is pending (BLK-01).

## 10. Error and failure handling

| General failure case | Behaviour |
|---|---|
| Invalid payload any path | Reject, log, no state change; no retry |
| Lost MQTT message | QoS 1 redelivery where enabled; command ACK timeout marks failure and sends stop; telemetry loss shows stale/missing values |
| Duplicate messages | Deduplicate using `msg_id` or `command_id`; store once; ignore late ACK |
| Broker down | Health degraded; commands fail clearly; device last will marks offline; no retained command |
| Device offline | Commands blocked; alerts raised; UI controls disabled |
| Backend restart | `C-STATE` reloads latest stored values; web clients reconnect; rover safety unaffected |
| Database busy/locked | Busy timeout; fail with rollback; do not retry unsafe write blindly; test concurrency (SEC-362) |
| AI service unavailable | 503; no partial result; other modules continue |
| AI abstain | Stored and shown as abstain with reason; not treated as a diagnosis |
| E-stop active | Hardware power cut; server state; no auto-resume; explicit reset needed |
| WebSocket disconnect | Client reconnect with backoff and re-subscribe; UI shows reconnecting |
| Clock skew on device | Store device time and server receive time; flag large skew (FT-DOC-27) |

## 11. Limitations

1. Payload schemas, timing values and retry settings are architecture-level; numeric values are proposed and `To be verified`.
2. MQTT QoS and deduplication behaviour are not tested in this architecture. Loss and duplicate tests are in Batch 7.
3. The simulator follows the same schema but cannot prove physical sensor behaviour.
4. GPS accuracy and rover position precision are not claimed (OQ-012).
5. SQLite history queries and volume limits are not measured yet.
6. No offline queue of commands exists. Commands issued while offline fail; the device remains stopped.
7. Estimated values (irrigation decisions, flow-based volume, AI confidence) depend on calibration and validation that are not done.
8. No over-the-air update path exists (EXC-13).

## 12. Design assumptions

| Ref / assumption | Detail |
|---|---|
| ASM-004 | Simulator uses the same schema as planned firmware |
| ASM-015 | No guaranteed internet at demo; no cloud dependency in flows |
| — | One backend process owns SQLite during a run |
| — | Device clock may be wrong; server receive time is always stored |
| — | Timing parameters (telemetry interval, hardware timeout, stale timeout, alert cooldown) are starting values and must be tuned by test |
| — | MQTT broker is reachable on localhost in development; LAN with authentication in hardware tests |

## 13. Acceptance criteria

| ID | Criterion | Verification |
|---|---|---|
| AC-DF-01 | All nine required flows are documented with every required attribute | Document review |
| AC-DF-02 | Data classes are distinguished; simulated values are never called measured | Text and diagram review |
| AC-DF-03 | Each physical command path shows backend auth, domain safety check and firmware validation | Flow review; Batch 7 tests |
| AC-DF-04 | Retry rules state that physical commands are not auto-retried; stop is safe state | Review |
| AC-DF-05 | Duplicate and replay handling is defined for all relevant paths | Review against SEC-312, SEC-329 |
| AC-DF-06 | Failure behaviour is defined for each flow | Review |
| AC-DF-07 | No unverified claim of position precision, latency or throughput | Review |

## 14. References

| Reference | Path |
|---|---|
| System architecture overview | `02_System_Architecture/01_System_Architecture_Overview.md` |
| High-level architecture | `02_System_Architecture/02_High_Level_Architecture.md` |
| Low-level architecture | `02_System_Architecture/03_Low_Level_Architecture.md` |
| Component architecture | `02_System_Architecture/06_Component_Architecture.md` |
| Communication architecture | `02_System_Architecture/08_Communication_Architecture.md` |
| Deployment architecture | `02_System_Architecture/09_Deployment_Architecture.md` |
| Source data flow diagrams | `docs/03_System_Architecture/FT-DOC-15_Data_Flow_Diagrams.md` |
| Source IoT communication | `docs/03_System_Architecture/FT-DOC-12_IoT_Communication_Architecture.md` |
| Source software architecture | `docs/03_System_Architecture/FT-DOC-11_Software_Architecture_Document.md` |
| Hardware architecture | `docs/05_Hardware_Design/FT-DOC-10_Hardware_Architecture_Document.md` |
| MQTT and ESP32 security | `docs/15_Security_and_Privacy/08_MQTT_AND_ESP32_SECURITY.md` |
| AI and ML security | `docs/15_Security_and_Privacy/11_AI_AND_ML_SECURITY.md` |
| Database and data security | `docs/15_Security_and_Privacy/09_DATABASE_AND_DATA_SECURITY.md` |

## 15. Status

`Draft – for review`. No part is `Implemented` or `Tested`.
