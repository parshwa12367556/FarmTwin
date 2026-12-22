# Low Level Architecture

| Field | Value |
|---|---|
| Document ID | PLAN-ARCH-03 |
| Title | Low Level Architecture |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-22 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created from the 02_System_Architecture structure request |
| 0.2.0 | 2026-12-22 | Developer | Replaced skeleton with full Batch 3 document: layers, service/domain rules, SQLite access rules, command state machine, failure handling |

## 1. Purpose

This document describes the low-level architecture inside the FarmTwin backend, the interactions with the AI service, frontend, simulator and firmware, and the data access rules for SQLite. It turns the high-level view (`02_High_Level_Architecture.md`) into implementable layer and component rules.

All parts are `Proposed design` unless marked `Approved baseline`. No code exists. Table schemas, API payloads and MQTT payloads are fixed in Batch 4 (`04_Database_Design/`, `05_Backend_and_API/`, `07_IoT_and_Communication/`).

## 2. Scope

In scope:

- Backend internal layers and dependency direction.
- Application service and domain rule responsibilities.
- SQLAlchemy data access layer and SQLite architecture rules (DBR-01..DBR-10).
- Command state machine and validation chain.
- Telemetry ingest, irrigation, alert, state and WebSocket fan-out logic.
- AI bridge and AI service boundaries.
- Firmware logic boundaries (provisional hardware).
- Logging, monitoring and security component responsibilities.
- Internal interfaces, error model and failure handling.

Out of scope: database table/field definitions, API paths and JSON schemas, MQTT topic payload details, hardware pin mapping, AI model internals, Digital Twin scene code.

## 3. Design overview

### 3.1 Layer model and dependency rule

| Layer | Components | Dependency rule |
|---|---|---|
| API (routers) | `C-API`, `C-AUTH` | May call services only. No SQL, no MQTT, no business rules. |
| Application service | `C-SVC` (`C-INGEST`, `C-CMD`, `C-IRR`, `C-ALERT`, `C-STATE`, `C-AIREST`) plus adapters `C-MQTT`, `C-WS` | Orchestrate use cases and transaction scope. Call domain rules and repositories. No HTTP objects. |
| Domain / business logic | `C-DOM` (`C-SAFE` rules, command state rules, irrigation rules, alert rules, role and range rules) | Pure rules. No database, network or framework access. |
| Data access | `C-DB` (repositories, SQLAlchemy models and sessions, migrations) | Only layer that touches `C-SQLITE`. No business rules. |
| Platform | `C-OBS` (`C-LOG`, `C-AUDIT`, `C-MON`), `C-FILES` | Cross-cutting; called by layers, never call services back. |

```mermaid
flowchart TB
    subgraph API_LAYER["API layer (routers m01..m22)"]
        R["C-API routers and Pydantic schemas"]
        AUTH["C-AUTH token and role guard"]
    end
    subgraph SVC_LAYER["Application service layer (C-SVC)"]
        ING["C-INGEST"]
        CMD["C-CMD"]
        IRR["C-IRR"]
        ALR["C-ALERT"]
        ST["C-STATE"]
        AIR["C-AIREST"]
        WS["C-WS"]
        MQ["C-MQTT adapter"]
    end
    subgraph DOM_LAYER["Domain and business logic layer (C-DOM)"]
        SAFE["C-SAFE interlocks"]
        CRULE["Command state rules"]
        IRULE["Irrigation thresholds and limits"]
        ARULE["Alert rules and cooldown"]
        RRULE["Role and validation rules"]
    end
    subgraph DAL_LAYER["Data access layer (C-DB)"]
        REPO["Repositories per table group"]
        ORM["SQLAlchemy models and sessions"]
        MIG["Controlled migrations"]
    end
    DB[("C-SQLITE FarmTwin.db")]
    FS[("C-FILES protected files")]
    OBS["C-OBS logs, audit, health"]
    R --> AUTH
    AUTH --> ING
    AUTH --> CMD
    AUTH --> IRR
    AUTH --> ALR
    AUTH --> AIR
    ING --> SAFE
    ING --> IRULE
    ING --> ARULE
    ING --> ST
    CMD --> SAFE
    CMD --> CRULE
    IRR --> IRULE
    IRR --> SAFE
    ALR --> ARULE
    AUTH --> RRULE
    ST --> WS
    CMD --> MQ
    AIR --> FS
    ING --> REPO
    CMD --> REPO
    ALR --> REPO
    REPO --> ORM
    ORM --> DB
    ORM --> MIG
    R --> OBS
    ING --> OBS
```

Figure PLAN-ARCH-03-1: Backend internal layers and dependency direction. Source: `docs/diagrams/PLAN-ARCH-03_Fig-1.mmd`.

Proposed repository layout (matches FT-DOC-11, Section 6):

```
backend/app/
├── main.py                  # FastAPI app, startup/shutdown, router include
├── core/                    # config, security, logging setup
├── db/                      # SQLAlchemy models, session factory, migrations
├── domain/                  # C-DOM pure rules (safety, command, irrigation, alert, roles)
├── services/                # C-SVC application services
├── integrations/            # C-MQTT, C-WS, AI HTTP client, file store
├── modules/                 # m01_auth ... m22_advisory (routers)
└── obs/                     # C-OBS logs, audit, health
ai_service/app/
├── main.py
├── routers/                 # disease, pest, deficiency, fertilizer, advisory
├── models/                  # model wrappers, abstain logic
├── registry/                # model names, versions, checksums
└── kb/                      # advisory entries (read only)
frontend/                    # Next.js, React, TypeScript, CSS app
simulator/sim_device.py      # C-SIM
```

## 4. Component responsibilities

### 4.1 API layer

| Rule | Detail |
|---|---|
| Router per module group | One router module for each of M01–M22 (module folder map in FT-DOC-11, Section 5) |
| Validation | Pydantic request/response models; reject with 422 and field errors before any service call |
| Authorisation | Role check on each protected route; default deny (`SEC-303`); object-level check for device, alert, result and report ownership (`SEC-327`) |
| Error conversion | Convert service/domain errors to HTTP status without internal detail (`SEC-334`) |
| No business logic | No if/else rules for safety, irrigation or command state in routers |

### 4.2 Application service layer

| Service | Responsibility | Transaction boundary | Calls |
|---|---|---|---|
| `C-INGEST` | Validate MQTT payload, deduplicate by `msg_id`, store telemetry with source label and both timestamps, update state, trigger alert and irrigation rules | One transaction per accepted telemetry record | `C-DOM`, `C-DB`, `C-STATE`, `C-ALERT`, `C-IRR` |
| `C-CMD` | Create command (`pending`), run validation and safety checks, publish MQTT command (`sent`), track ACK/timeout, publish stop on timeout | One transaction per state change | `C-DOM` (safety, replay, range), `C-DB`, `C-MQTT`, `C-WS` |
| `C-IRR` | Apply threshold and manual irrigation rules in auto or manual mode with run-time and tank limits | One transaction per irrigation action | `C-DOM`, `C-CMD`, `C-DB` |
| `C-ALERT` | Create, suppress with cooldown, acknowledge and clear threshold/fault/safety alerts | One transaction per alert state change | `C-DOM`, `C-DB`, `C-WS` |
| `C-STATE` | In-memory latest snapshot per device; reload latest stored values on restart | No direct DB write; reads via `C-DB` on startup | `C-DB`, `C-WS` |
| `C-AIREST` | Validate image/structured input, call AI service with timeout, validate response, store result with model version, confidence and abstain flag | One transaction per stored result | `C-FILES`, `C-AISERV` HTTP, `C-DB`, `C-WS` |
| `C-WS` | Authenticate WebSocket, subscribe client to permitted device, broadcast state events | No DB write | `C-AUTH`, `C-STATE` |
| `C-MQTT` adapter | Paho client thread: subscribe, validate topic identity, hand payload to `C-INGEST`/`C-CMD`, publish with timeout, reconnect with backoff | None (message handling calls services) | `C-BROKER`, `C-INGEST`, `C-CMD`, `C-STATE` |

### 4.3 Domain and business logic layer

| Domain rule | Key rules | Source |
|---|---|---|
| Safety interlocks (`C-SAFE`) | Refuse command when E-stop active, device offline, battery below limit, obstacle present, tank below minimum for pump, command expiry/replay, one active movement command | FR-M06-02, FR-M06-03, FR-M08-03, FR-M08-06, FR-M17-02 |
| Command state rules | States and allowed transitions (Section 8.1); late or duplicate ACK ignored | FR-M06-06, FR-M12-06, SEC-312 |
| Irrigation rules | Start when moisture below start threshold and tank above minimum; stop at stop threshold, max run time or low tank; no action when E-stop active; no auto-resume | FR-M08-01, FR-M08-04..06, FR-M09-02..03 |
| Alert rules | Threshold, fault and safety alerts with cooldown; open/acknowledged/cleared | FR-M13-01..06 |
| Role and range rules | Three roles (administrator, operator, viewer); value range checks per sensor type; reject out-of-range values | FR-M01-02, FR-M04-04, FR-M05-04, FR-M10-05 |

All domain rules are pure functions/classes. They do not read the database. The service passes needed settings and state as arguments.

### 4.4 Data access layer and SQLite architecture

| Item | Architecture rule | Requirement |
|---|---|---|
| Database access | Only `C-DB` opens `C-SQLITE`. Browser, AI service and firmware never open it. | AR-01, ADR-001 |
| ORM | SQLAlchemy models, sessions and repositories. No raw SQL built from user strings. Parameterised queries only. | DBR-02, SEC-325 |
| Schema and migrations | Controlled, tracked migrations; no automatic schema edits. Back up `FarmTwin.db` before a migration. | DBR-06, SEC-358 |
| Foreign-key enforcement | `PRAGMA foreign_keys=ON` on every connection. | DBR-04, SEC-361 |
| Constraints | Unique device ID, unique `command_id`, unique telemetry `msg_id` per device, not-null keys, foreign keys, value checks where possible. | DBR-03, SEC-328 |
| Indexes | Planned on device ID plus timestamp for telemetry, commands, alerts and AI results. Exact index list is fixed in Batch 4 (`06_Indexes_and_Query_Strategy.md`). | DBR-03 |
| Transactions | Multi-step state changes (command state, irrigation event, alert state) run in one transaction. Roll back on error. | SEC-361, NFR-DATA-01 |
| Concurrency | One backend process owns the database (single-writer). WAL journal mode and a busy timeout where suitable. Read/write concurrency must be tested. | DBR-05, SEC-362 |
| Connection lifecycle | Session per request or per handled MQTT message; short-lived sessions; no long-lived write connection across the event loop. | Proposed design |
| Backup and restore | Backup copy before migrations and before the demo; restore test recorded with evidence. Backup file protected outside web folders. | DBR-07, DBR-10, SEC-330, SEC-358 |
| Integrity checking | Integrity check run on the database file after restore and during tests; exact command planned in Batch 4 tests (ST-DB). | DBR-10 |
| Retention and archival | Telemetry retention and archival policy is configurable, not hard-coded; deletion needs export or confirmation. | DBR-08, SEC-363 |
| File protection | Database file and backups are not in a web-served folder; access limited to the backend process and the developer account. | SEC-330 |
| Password storage | Passwords stored only as a salted hash. Hash choice DEC-012 pending. | DBR-09, SEC-301 |

SQLite limits that must be tested and not assumed: simultaneous writer count, sustained telemetry insert rate, database size over a demo history, backup/restore duration, and WAL behaviour under concurrent API reads.

### 4.5 AI service

| Rule | Detail |
|---|---|
| Separation | `farmtwin-ai` is a separate local FastAPI process on localhost:8001 (DEC-009 pending). |
| Trusted path | `C-AIREST` is the only caller. Requests carry `FT_AI_TOKEN`. |
| Output contract | Every response has label or detections, confidence, abstain flag, abstain reason, model name and version, limitation text. |
| Abstain | Low confidence, unsupported crop, unsupported input or bad image returns abstain; it is not a diagnosis. |
| No database writes | The AI service reads model/KB files and returns data. `C-AIREST` stores results. |
| No actuation | AI output never creates movement, pump or chemical commands (`SEC-340`). |
| Model loading | `C-MODELS` loads only registered model name/version files from `C-FILES` with checksum check (`SEC-337`). |

### 4.6 Firmware logic (provisional)

| Rule | Detail |
|---|---|
| Boot state | Motor PWM off and pump off. No start from stored state. |
| Sensor loop | Read sensors on a fixed interval, validate ranges, publish telemetry with sender-set source label (`measured`). |
| Command handler | Validate JSON, type allowlist, parameter ranges, device ID, expiry, single-use command ID and interlocks. Reject with ACK `rejected` and reason; accept with ACK after checks. |
| Safety loop | Obstacle stop, low-battery stop, tank-empty pump block, deadman timeout stop. Stops are local and independent of the backend. |
| E-stop | Physical latching switch cuts actuator power in hardware. Optional sense input reports state as an event (OQ-007 pending). |
| No auto-resume | After a stop, device stays stopped until on-site reset and an explicit new command. |
| Hardware parameters | GPIO map, thresholds, motor current and battery limits are `To be verified` in Batch 5. |

### 4.7 Logging, monitoring and security components

| Component | Responsibility |
|---|---|
| `C-LOG` | Structured operational logs with UTC time, component ID, device ID and request/command ID. No passwords, tokens or secrets. |
| `C-AUDIT` | Security and audit events: login success/failure, lockout, logout, role/user change, device enable/disable, command refusal by interlock, settings change, safety event (`SEC-351`). Stored in SQLite or append-only file and included in backups. |
| `C-MON` | Health check for database, broker availability and AI service reachability (`FR-M18-03`); reports state to `/health`. |
| `C-AUTH` | Login, token issue/verify, role guard, failed-login delay/lock (`SEC-301..307`). |

## 5. Technical decisions

| Decision | Choice | Status |
|---|---|---|
| Backend style | Modular monolith in one FastAPI process | Proposed design |
| Internal layering | Router → application service → domain → repository → model | Proposed design |
| Database | SQLite only, SQLAlchemy ORM, controlled migrations | Approved baseline (ADR-001) |
| Concurrency | Single-writer process; WAL and busy timeout where suitable; test required | Proposed design |
| Realtime link | FastAPI native WebSocket `/ws` | Pending decision (DEC-006) |
| AI inference | Separate local FastAPI service | Pending decision (DEC-009) |
| Frontend delivery | Next.js server or static export via FastAPI | Pending decision (DEC-008) |
| Password hash | Argon2id or bcrypt | Pending decision (DEC-012) |
| Background jobs | In-process asyncio tasks or threads: command timeout, device offline, alert cooldown, stale sensor monitor | Proposed design |
| Simulator | Python script publishing the firmware schema | Pending decision (DEC-005) |

## 6. Dependencies

| Layer | Depends on | Must not depend on |
|---|---|---|
| API | `C-SVC`, `C-AUTH`, `C-OBS` | `C-DB` directly, `C-MQTT`, `C-BROKER` |
| Services | `C-DOM`, `C-DB`, `C-MQTT`, `C-WS`, `C-FILES`, `C-AIREST`, `C-OBS` | FastAPI request objects |
| Domain | Standard data types and settings arguments | `C-DB`, network, `C-MQTT` |
| Data access | `C-SQLITE`, SQLAlchemy | `C-SVC`, `C-API` |
| `C-MQTT` | `C-BROKER`, services | HTTP |
| `C-AIREST` | AI service HTTP client, `C-DB`, `C-FILES` | Actuator or MQTT command path |
| `C-WS` | `C-AUTH`, `C-STATE` | `C-DB` writes |
| Firmware | `C-BROKER`, sensors, actuators, power | Backend for safety decisions |

## 7. Interfaces

### 7.1 Internal service contracts (proposed names, no code yet)

| Contract | Input | Output | Errors |
|---|---|---|---|
| `ingest.handle_telemetry(payload)` | Validated MQTT telemetry dict | Stored record id, snapshot update | `InvalidSchema`, `DuplicateMessage`, `OutOfRange` |
| `command.create(device_id, type, params, user)` | Command request | Command record (`pending`/`stopped_safety`) | `ValidationError`, `InterlockRefused`, `DeviceOffline` |
| `command.handle_ack(payload)` | ACK dict | Updated command state | `UnknownCommand`, `ExpiredCommand` (ignored/logged) |
| `irrigation.evaluate(device_id, snapshot)` | Device ID, latest values, mode | Irrigation decision or no action | `SettingsMissing` |
| `alert.evaluate(device_id, values)` | Device ID, sensor values, events | Alert create/skip decision | — |
| `state.get_snapshot(device_id)` | Device ID | Snapshot | `DeviceNotFound` |
| `ai.analyze(task, file, structured)` | Task, image path, input fields | Validated AI result | `InvalidInput`, `AiUnavailable`, `Abstain` |
| `auth.verify_token(token)` | Token | User id, role | `Unauthorized` |
| `auth.check_role(user, required)` | User, role | Allow/deny | `Forbidden` |
| `db.<entity>.repository` methods | ORM models | ORM models | `DatabaseError` |

### 7.2 External interfaces

REST, WebSocket, MQTT and AI HTTP contracts are summarized in `08_Communication_Architecture.md`. Exact payloads are fixed in Batch 4.

## 8. Data flow

### 8.1 Command state machine

| Current state | Event | Next state | Side effect |
|---|---|---|---|
| (none) | Command request accepted | `pending` | Record created |
| `pending` | Safety or validation check fails | `stopped_safety` or `rejected` | Reason recorded; event logged; no publish |
| `pending` | Checks pass; MQTT publish succeeds | `sent` | `command_id`, `expires_at`; WebSocket event |
| `pending` | MQTT publish fails | `failed` | Reason "broker unavailable"; WebSocket event |
| `sent` | Device ACK `accepted` or `executed` | `acknowledged` | WebSocket event |
| `sent` | Device ACK `rejected` or `failed` | `rejected` or `failed` | Reason stored; WebSocket event |
| `sent` | Timeout before ACK | `failed` | Stop command published; alert if required; WebSocket event |
| `sent` | Safety stop event or E-stop | `stopped_safety` | Alert and state update |
| Any | Duplicate or late ACK | Unchanged | Ignore and log (`SEC-312`) |

Rules: only one active movement command per device; `acknowledged` is the only state that proves the device replied; `sent` is never shown as completed.

### 8.2 Telemetry ingest pipeline

1. `C-MQTT` receives a message and passes topic and payload to `C-INGEST`.
2. Schema version and required fields check; bad message is rejected and logged, not retried.
3. Duplicate `msg_id` per device check; duplicate is ignored.
4. Physical range check per field; invalid field is rejected and logged.
5. Store record in `C-SQLITE` with source label, device timestamp and server receive time.
6. Update `C-STATE` snapshot.
7. Emit `telemetry.update` to `C-WS`.
8. Call `C-ALERT` and `C-IRR` when rules apply.

### 8.3 Irrigation flow

1. Telemetry update or manual request starts `C-IRR`.
2. In manual mode, only an explicit user command requests the pump, and it still passes `C-SAFE`.
3. In auto mode: check E-stop, pump state, moisture thresholds, tank minimum and max run time.
4. Request pump on/off through `C-CMD` (same safety and ACK chain as a user command).
5. Record irrigation event, run time and volume (flow sensor readings are measured; volume estimates are labelled as estimated until calibrated).

### 8.4 Alert flow

1. Sensor value breach, device event or safety event arrives.
2. `C-ALERT` checks cooldown and open-alert state.
3. Creates or updates alert; writes safety log for safety events.
4. Sends `alert.update` over WebSocket and stores in `C-SQLITE`.

### 8.5 Live state and WebSocket fan-out

1. `C-STATE` holds one snapshot per device in memory.
2. Snapshot fields: device ID, online and last-seen, source, sensor values with unit and timestamps, battery, pump (reported state and command state), movement, safety state, open alert count.
3. Database write and broadcast use the same validated record.
4. On backend restart, `C-STATE` reloads the latest stored values.
5. The Digital Twin reads only snapshot and event data.

### 8.6 AI flow

1. User uploads an image or submits structured input through `C-API`.
2. `C-AIREST` validates file type, size, task and fields; rejects invalid input with 4xx and stores nothing.
3. Calls the AI service with timeout and token.
4. Validates the response contract; calls `C-MODELS`-registered version metadata.
5. Stores result and file metadata in `C-SQLITE` and file in `C-FILES`.
6. Emits `ai.result` event; returns result to the UI with confidence, abstain and limitation text.

### 8.7 Firmware telemetry and command flow

1. Firmware reads sensors, validates ranges and publishes telemetry with `source: measured`.
2. Firmware subscribes only to its own `cmd` topic.
3. On command: validates, checks interlocks, acts or rejects, publishes ACK.
4. On obstacle, low battery, tank empty or timeout: stops locally and publishes an event.
5. On link loss: deadman timeout stops actuators; device stays stopped until reset and explicit command.

## 9. Security considerations

| Area | Rule | Controls |
|---|---|---|
| SQL injection | Parameterised SQLAlchemy queries only; repository boundary | SEC-325 |
| Input validation | Pydantic schemas, range checks, enums, size limits; reject without state change | SEC-326, SEC-311 |
| Authorisation | Role check on every protected route and WebSocket action; object-level access for device, alert, result and report | SEC-303, SEC-327, SEC-333 |
| Secrets | Loaded from ignored env file; never logged or returned to the browser; no secrets in frontend bundles | SEC-314, SEC-355, SEC-352 |
| Audit | Security events logged with UTC time; no secrets; included in backups | SEC-351, SEC-352, SEC-354 |
| Replay and duplicates | Single-use `command_id` with expiry; duplicate ACK ignored; telemetry `msg_id` dedupe | SEC-312, SEC-329 |
| SQLite file | Not web-served; protected folder; foreign keys on; constraints; transactions | SEC-328, SEC-330, SEC-361 |
| File upload | Content-type check, extension allowlist, size limit, safe stored name, outside public folder | SEC-335, SEC-336, SEC-341 |
| AI | Registered model versions with checksum; confidence/abstain; no actuator path | SEC-337..340 |
| Firmware | Command validation and safe limits independent of backend; no auto-resume; E-stop cuts power | SEC-317..324 |
| WebSocket | Token before subscription; origin check; device permission check; message size/count limit | SEC-333 |
| Error details | Generic external error; detail only in server logs | SEC-334 |

No control is `Implemented` or `Verified`; baseline controls SEC-001..SEC-300 are not mapped yet (BLK-01).

## 10. Error and failure handling

| Case | Handling |
|---|---|
| Validation error | 422 with field errors; no state change |
| Unauthorised / forbidden | 401 / 403; event logged |
| Unknown device or resource | 404; event logged |
| Malformed MQTT | Reject, log topic and message ID; no retry |
| Duplicate telemetry | Ignore duplicate; store once |
| Broker disconnected | Reconnect with backoff; health degraded; commands fail with clear reason |
| MQTT publish failure | Command state `failed`; log |
| Command timeout | State `failed`; publish stop command; alert if required |
| Unknown/expired ACK | Ignore and log |
| AI timeout or error | 503 with clear message; no partial result stored |
| AI abstain | Stored as abstain with reason; returned as abstain, not an error |
| File storage error | Reject transaction; no orphan metadata |
| Database error | Roll back; generic 5xx; log detail |
| WebSocket drop | Server drops client; client reconnects and re-subscribes |
| Device offline | Commands blocked; alert raised |
| E-stop | Hardware power cut; server state reflects it; no auto-resume |

Log rules: UTC timestamps; component ID, device ID, request or command ID; no passwords, tokens or secrets.

## 11. Limitations

1. Single backend process; in-memory state store is lost on restart and reloaded from SQLite.
2. SQLite single-writer limits are not measured yet. WAL and busy timeout values are `To be verified`.
3. Domain rules depend on settings values that are not fixed yet (thresholds, timeouts, limits).
4. Firmware logic is described at architecture level only; GPIO, electrical limits and E-stop wiring are `To be verified`.
5. AI output quality and abstain thresholds are not measured.
6. The simulator shares the schema but cannot prove physical behaviour.
7. Background job intervals are proposed and `To be verified`.

## 12. Design assumptions

| Ref | Assumption |
|---|---|
| ASM-004 | Simulator uses the same schema as planned firmware |
| ASM-010 | Soil pH sensors need regular calibration to be trusted |
| ASM-011 | ESP32 pin count is sufficient |
| ASM-012 | AI models fit in 8 GB RAM |
| — | One backend process owns the database during a run |
| — | Command and telemetry volumes fit SQLite for the demo history (test required) |
| — | Settings values are stored in SQLite and read by services at runtime |

## 13. Acceptance criteria

| ID | Criterion | Verification |
|---|---|---|
| AC-LLD-01 | Layer dependency rules are stated and respected in the design | Architecture review |
| AC-LLD-02 | Every physical command passes role check, domain safety check, command state machine, MQTT, firmware validation | Flow review; Batch 7 tests |
| AC-LLD-03 | SQLite rules DBR-01..DBR-10 are reflected in the data access layer design | Review against ADR-001 |
| AC-LLD-04 | Command state transitions match FT-DOC-12 and FT-DOC-18 | Cross-document check |
| AC-LLD-05 | No AI service database write path and no AI actuator path exist | Architecture review |
| AC-LLD-06 | Every failure case has a defined behaviour | Review of Section 10 |
| AC-LLD-07 | Concurrency and volume assumptions are marked for test, not assumed true | Review of limitations |

## 14. References

| Reference | Path |
|---|---|
| System architecture overview | `02_System_Architecture/01_System_Architecture_Overview.md` |
| High-level architecture | `02_System_Architecture/02_High_Level_Architecture.md` |
| Component architecture | `02_System_Architecture/06_Component_Architecture.md` |
| Data flow architecture | `02_System_Architecture/07_Data_Flow_Architecture.md` |
| Communication architecture | `02_System_Architecture/08_Communication_Architecture.md` |
| Deployment architecture | `02_System_Architecture/09_Deployment_Architecture.md` |
| Technology stack | `02_System_Architecture/04_Technology_Stack.md` |
| Source software architecture | `docs/03_System_Architecture/FT-DOC-11_Software_Architecture_Document.md` |
| Source IoT communication | `docs/03_System_Architecture/FT-DOC-12_IoT_Communication_Architecture.md` |
| Source data flow | `docs/03_System_Architecture/FT-DOC-15_Data_Flow_Diagrams.md` |
| Technology decision | `docs/03_System_Architecture/ADR-001-Technology-Stack.md` |
| Database security | `docs/15_Security_and_Privacy/09_DATABASE_AND_DATA_SECURITY.md` |
| MQTT and ESP32 security | `docs/15_Security_and_Privacy/08_MQTT_AND_ESP32_SECURITY.md` |

## 15. Status

`Draft – for review`. No part is `Implemented` or `Tested`.
