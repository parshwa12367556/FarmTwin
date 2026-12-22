# BE-001 – Backend Architecture and Requirements Review

| Field | Value |
|---|---|
| Document ID | BE-001 |
| Title | Backend Architecture and Requirements Review |
| Version | 0.1.0 |
| Status | Draft – for review (backend development Batch 01) |
| Date | 2026-12-22 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover backend |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-22 | Developer | Initial backend architecture and requirements review (BE-001) |

## 1. Purpose and scope

### 1.1 Purpose

This document records the BE-001 review of the approved FarmTwin documentation before backend coding starts. It checks the technology stack, the 22 approved modules, backend requirements, security requirements, existing architectural conflicts and unresolved decisions. It gives the implementation specification for the backend development tasks.

### 1.2 Scope

In scope:

- Review of Batch 1, Batch 2 and Batch 3 documentation relevant to the backend.
- Verification of the backend technology stack: Python, FastAPI, SQLite only, SQLAlchemy, MQTT, Mosquitto, Paho-MQTT, pytest, OpenAPI, Python AI services.
- Backend responsibilities for M01–M22.
- Backend layering, database integration, API, authentication, MQTT, Digital Twin, AI, safety and security requirements.
- Conflicts, unresolved decisions, dependencies, risks and recommended sequence.

Out of scope: implementation, API endpoints, database tables, migrations, dependency installation, MQTT services, AI services, Digital Twin services, frontend changes and hardware. Batch 3 approval is not requested here.

### 1.3 Review basis

| Area | Documents inspected |
|---|---|
| Batch 1 foundation | `docs/01_Project_Foundation/FT-DOC-01..06`, `docs/00_Project_Management/FT-PM-01..05` |
| Batch 2 requirements | `docs/02_Requirements/FT-DOC-07_Requirements_Specification.md` |
| Batch 3 architecture | `docs/02_System_Architecture/01..10`, `docs/03_System_Architecture/FT-DOC-09..12, 15..20`, `ADR-001` |
| Backend/API working docs | `docs/05_Backend_and_API/01_Backend_Architecture.md` and other files in that folder |
| Database working docs | `docs/04_Database_Design/01_SQLite_Database_Architecture.md` and other files |
| Security set | `docs/15_Security_and_Privacy/02_FARMTWIN_SECURITY_REQUIREMENTS.md`, `04_THREAT_MODEL.md`, `05_SECURITY_ARCHITECTURE.md`, `06`, `07`, `08`, `09`, `11`, `13`, `15` |
| Batch 3 review report | `docs/00_Project_Management/12_Batch_3_Review_Report.md` |
| Requirements working docs | `docs/01_Requirements_and_Analysis/04_Non_Functional_Requirements.md`, `08_AI_Requirements.md`, `09_Digital_Twin_Requirements.md` |

## 2. Existing architecture summary

### 2.1 Architectural style

| Item | Architecture rule | Label |
|---|---|---|
| Backend style | Modular monolith in one FastAPI process (`farmtwin-api`, port 8000) | Proposed design (ARCH-01..03) |
| Internal layering | Router (API) → application service → domain rule → repository/data access → model | Proposed design |
| AI service | Separate local FastAPI process (`farmtwin-ai`, localhost:8001), called only by `C-AIREST` | Pending decision (DEC-009) |
| Database | SQLite only, single file `FarmTwin.db`, SQLAlchemy ORM | Approved baseline (ADR-001, closes DEC-004) |
| IoT link | MQTT v1 on Mosquitto, Paho-MQTT client in a background thread | Approved stack; broker host DEC-003 pending |
| Live UI | WebSocket `/ws` | Pending decision (DEC-006) |
| Frontend | Next.js, React, TypeScript, CSS; Chart.js, Three.js, Leaflet | Approved baseline (ADR-001) |
| File storage | Protected local files (images, model artifacts); metadata and references in SQLite | Approved baseline (ADR-001) |
| Firmware | ESP32 DevKit V1, Arduino framework (provisional hardware) | Approved baseline |

### 2.2 Hard architecture rules that constrain the backend

| ID | Rule |
|---|---|
| AR-01 | The browser never connects to SQLite. Only the backend data access layer (`C-DB`) uses SQLAlchemy and SQLite. |
| AR-02 | A browser command never activates a physical actuator directly. Every physical command passes backend authentication, role authorisation, validation, safety checks (`C-SAFE`), MQTT delivery and device-side validation (`C-FW`). |
| AR-03 | Only the device or the simulator produces telemetry. The backend never edits measured values. Every stored value keeps its source label (`measured` or `simulated`). |
| AR-04 | The AI service never writes the database. Only `C-AIREST` stores AI results. |
| AR-05 | The AI service and advisory output never command motors, pump or chemical treatment (`SEC-340`). |
| AR-06 | The physical emergency stop and firmware interlocks work without the backend or network. |
| AR-07 | Safety is local first. The backend safety layer repeats the checks as a second layer. Stop is the safe state. No automatic resume (FR-M17-05, SEC-322). |
| AR-08 | Simulated mode cannot silently control the physical rover. The simulator has its own device ID and broker credential; broker ACLs block cross-topic use (`SEC-344`). |
| AR-09 | SQLite is the only application database. MQTT is a communication protocol, not a database. |
| AR-10 | No frontend control can set a sensor value or a device state. State comes only from server events (`SEC-342`). |

### 2.3 Logical components already defined

| Component IDs | Role |
|---|---|
| `C-API`, `C-AUTH`, `C-SVC`, `C-DOM`/`C-SAFE`, `C-DB`, `C-SQLITE`, `C-MQTT`, `C-WS`, `C-OBS`, `C-AIREST`, `C-FILES` | Backend and shared components |
| `C-INGEST`, `C-CMD`, `C-IRR`, `C-ALERT`, `C-STATE` | Backend services |
| `C-AISERV`, `C-FERT`, `C-KB`, `C-MODELS` | AI service components |
| `C-BROKER` | Mosquitto broker |
| `C-FW`, `C-SENSE`, `C-ACT`, `C-SIM` | Firmware, hardware and simulator |
| `C-WEB`, `C-RC`, `C-DT`, `C-MAP`, `C-CH` | Presentation |

New IDs added in the Batch 3 architecture set: `C-RC`, `C-SVC`, `C-DOM`, `C-SQLITE`, `C-FILES`, `C-OBS`, `C-SENSE`, `C-ACT` (proposed design).

### 2.4 Approval status of the source documentation

| Document set | Status found | Approval evidence in repository |
|---|---|---|
| Batch 1 – foundation and management | FT-PM-01 records Batch 1 as approved 2026-12-21 | Index entry only; headers of several documents still show draft |
| Batch 2 – requirements | FT-PM-01 records Batch 2 as approved 2026-12-21; FT-DOC-07 header shows `Draft – for review` | Conflicts with the index (see Section 14, ACF-02) |
| Batch 3 – architecture, UI/UX, diagrams | `Draft – for review`; 10 architecture documents now complete as drafts; UI/UX and missing UML categories are not complete | **No Batch 3 approval record found** |
| ADR-001 technology stack | `Approved` (2026-12-21) | ADR-001 revision history and FT-PM-03 |
| DEC-014 numbered tree | `Approved` (2026-12-21) | FT-PM-03 Section 4 |
| DEC-004 database engine | Closed by ADR-001 (SQLite only) | FT-PM-03 Section 4 |

**Conclusion:** Batch 3 is **not approved**. Backend work in this batch creates only a review document and empty folder structure. It does not claim that Batch 3 is approved.

## 3. Approved technology stack

| Component | Required technology | Status | Backend notes |
|---|---|---|---|
| Programming language | Python | Approved baseline (ADR-001) | Backend and AI service |
| Backend framework | FastAPI | Approved baseline (ADR-001) | `farmtwin-api`, port 8000 |
| Database | SQLite ONLY, single file `FarmTwin.db` | Approved baseline (ADR-001, DBR-01) | No PostgreSQL, MongoDB, MySQL, Redis or other database |
| ORM | SQLAlchemy | Approved baseline (ADR-001, DBR-02) | Repositories and models; parameterised queries only |
| Database migrations | Alembic, if consistent with approved architecture | **Proposed** – consistent with DBR-06 and FastAPI/SQLAlchemy; ADR-001 names no migration tool | No migration files or configuration in BE-002 |
| Database rules | Foreign keys on, indexes, constraints, transactions, WAL and busy timeout where suitable, backup/restore, retention | Approved baseline (DBR-03..DBR-10) | See Section 6 |
| IoT communication | MQTT v1 | Approved baseline (ADR-001) | Topic tree baseline in `08_Communication_Architecture.md` |
| MQTT broker | Eclipse Mosquitto | Approved baseline (ADR-001) | Local Mosquitto recommended (DEC-003 pending) |
| MQTT client | Paho-MQTT | Approved baseline (ADR-001) | Background thread in the backend process |
| Testing | pytest | Required by this batch brief; consistent with NFR-COMP-05 | Not installed or configured in BE-002 |
| API documentation | FastAPI OpenAPI | Approved baseline (FastAPI) | Generated by FastAPI; not implemented yet |
| AI integration | Python-based services | Approved baseline (ADR-001) | Local AI service proposed (DEC-009 pending) |
| Frontend stack | Next.js, React, TypeScript, CSS | Approved baseline (ADR-001) | Not in backend scope |
| Excluded technology | PostgreSQL, MongoDB, MySQL, Redis, GraphQL, native mobile apps | Excluded (ADR-001, FT-DOC-08 EXC-05) | Must not appear in backend code or configuration |

No dependency is installed in BE-002. Exact package versions are pinned later (`requirements.txt` is currently empty; NFR-COMP-05).

## 4. Backend responsibilities for all 22 modules

| Module | Backend responsibility | Components | Key requirements | Phase |
|---|---|---|---|---|
| M01 Authentication and User Management | Login, password verification, token issue/verify, role check, user CRUD by administrator, failed-login delay/lock, audit events | `C-API`, `C-AUTH`, `C-DB`, `C-OBS` | FR-M01-01..05, NFR-SEC-01..03, SEC-301..307 | PH-04 |
| M02 Robot and Device Management | Register/edit/disable devices, unique device ID and secret record, online/offline state via heartbeat or last will, broker credential handling | `C-API`, `C-CMD`, `C-STATE`, `C-DB`, `C-OBS` | FR-M02-01..05, SEC-304, SEC-316 | PH-04 |
| M03 Main Dashboard | Serve latest snapshot per device, alert count, latest command state; live updates over WebSocket | `C-API`, `C-WS`, `C-STATE`, `C-API` | FR-M03-01..05, NFR-PERF-01 | PH-02, PH-03 |
| M04 Soil Monitoring | Accept and store soil moisture and pH telemetry with source, UTC time and schema version; thresholds per device and crop; stale marking; raw/calibrated values | `C-INGEST`, `C-DB`, `C-STATE`, `C-API` | FR-M04-01..05, NFR-DATA-01, NFR-DATA-05 | PH-05 |
| M05 Environmental Monitoring | Accept and store temperature, humidity and rain telemetry; range rejection (DHT22); rain event start/end; threshold alerts | `C-INGEST`, `C-DB`, `C-ALERT`, `C-DOM` | FR-M05-01..05 | PH-05 |
| M06 Robot Movement and Control | Create movement/stop commands, role and domain checks, one active movement command per device, publish MQTT, track ACK and timeout, publish stop on timeout | `C-API`, `C-CMD`, `C-DOM`/`C-SAFE`, `C-MQTT`, `C-DB` | FR-M06-01..06, NFR-REL-03, SEC-312, SEC-315, SEC-345 | PH-06 |
| M07 GPS Tracking and Mapping | Accept and store GPS latitude, longitude, fix state and accuracy; drop or flag no-fix reports; label measured data only; serve track history | `C-INGEST`, `C-DB`, `C-API` | FR-M07-01..05, SEC-347 | PH-06 |
| M08 Smart Irrigation Management | Irrigation modes off/manual/automatic; hysteresis rule engine; pump commands through safety chain; max run time; irrigation event log; no auto-resume | `C-IRR`, `C-DOM`/`C-SAFE`, `C-CMD`, `C-DB`, `C-API` | FR-M08-01..06, NFR-REL-04 | PH-07 |
| M09 Water Tank and Flow Management | Accept tank level and flow telemetry; pumped volume calculation per irrigation event; tank-low alert and pump block; flow fault detection | `C-INGEST`, `C-IRR`, `C-ALERT`, `C-DB` | FR-M09-01..05 | PH-07 |
| M10 Battery and Solar Power Management | Accept battery voltage, battery level and solar charge telemetry; low-battery alert; block motor/pump commands while low; range rejection | `C-INGEST`, `C-ALERT`, `C-DOM`/`C-SAFE`, `C-DB` | FR-M10-01..05 | PH-07 |
| M11 Real-Time Digital Twin | Serve snapshot and state events for the Twin over WebSocket; no position computation; source and stale labels; movement state from command/ACK vs GPS | `C-WS`, `C-STATE`, `C-API` | FR-M11-01..06, SEC-342..345 | PH-09 |
| M12 IoT and Communication Management | MQTT connect/subscribe/publish, topic schema validation, per-device credentials and ACL, offline detection, ACK correlation, WebSocket broadcast | `C-MQTT`, `C-INGEST`, `C-CMD`, `C-WS`, `C-DB` | FR-M12-01..07, SEC-308..316 | PH-08 |
| M13 Alerts and Notification Management | Threshold, fault and safety alerts with severity, timestamp, device ID and status (open/acknowledged/cleared); cooldown; alert history and export | `C-ALERT`, `C-DOM`, `C-WS`, `C-API`, `C-DB` | FR-M13-01..06 | PH-10 |
| M14 Historical Data and Analytics | History query by device, sensor and range; min/max/avg; time-bucket aggregation; source labels; permission-limited device access | `C-API`, `C-DB` | FR-M14-01..05, NFR-PERF-03 | PH-10 |
| M15 Reports and Export | CSV export of telemetry, alert and command logs; summary report; include source label and UTC timestamps | `C-API`, `C-DB` | FR-M15-01..04 | PH-10 |
| M16 Settings and Configuration | Thresholds per device, crop profiles for seven crops, irrigation limits; range validation; settings change log; reject invalid values | `C-API`, `C-DB`, `C-OBS` | FR-M16-01..05, NFR-MAINT-04 | PH-03 |
| M17 Safety and Fault Management | Store E-stop state; check interlocks before publishing actuator commands; store fault codes; safe stop on link loss/timeout; no auto-resume; log safety events | `C-SAFE` (rules in `C-DOM`), `C-CMD`, `C-ALERT`, `C-OBS`, `C-DB` | FR-M17-01..06, NFR-REL-03/04, SEC-315, SEC-320..322 | PH-06, PH-07 |
| M18 Testing and System Integration | Health endpoint for database, broker and AI; support end-to-end flow; simulator parity and fault injection support | `C-API`, `C-MON`, `C-STATE`, `C-SIM` | FR-M18-01..04 | PH-08, PH-14 |
| M19 AI Crop Identification and Disease Detection | Accept image upload with type/size checks; call AI service; store result with model name/version, confidence, abstain, image reference and timestamp; record human confirmation | `C-API`, `C-AIREST`, `C-FILES`, `C-DB` | FR-M19-01..06, NFR-USE-04, SEC-335..341 | PH-13 |
| M20 AI Pest Identification and Risk Detection | Accept image upload; call AI service; store detections, confidence, risk level and timestamp; abstain/unable-to-assess path; no "no pest" on empty detection | `C-API`, `C-AIREST`, `C-FILES`, `C-DB` | FR-M20-01..06, SEC-335..341 | PH-13 |
| M21 AI Nutrient Deficiency and Fertilizer Recommendation | Accept image and structured input; validate crop, growth stage and required soil fields; rule-based fertilizer result; store inputs, outputs, version and timestamp | `C-API`, `C-AIREST`, `C-AISERV`, `C-FERT`, `C-DB` | FR-M21-01..06, SEC-340 | PH-13 |
| M22 AI Pest and Disease Management Advisory | Serve sourced advisory entries from the knowledge base by crop and issue; show citation and verification status; no free generation; no chemical prescription | `C-API`, `C-AIREST`, `C-KB` | FR-M22-01..06, SEC-340 | PH-13 |

Missing backend responsibilities or architectural conflicts found in this mapping:

1. Audit logging (`C-AUDIT`) is required by M01, M02, M16 and M17 but is not a module of its own. It belongs to the cross-cutting `C-OBS` component, not a new module.
2. Notification delivery beyond in-app alerts (for example email or SMS) is not in the approved scope and must not be added.
3. Crop identification is part of M19 (FR-M19-02); it is not a separate module.
4. Commands for device mode change and reset (seen in firmware validation rules) need clear module ownership: mode change belongs to M08/M06; reset request and E-stop state handling belong to M17. This is noted for the API design in Batch 4.
5. WebSocket state delivery for M03 and M11 is shared (`C-WS`), so the backend must not duplicate event logic per module.

## 5. Proposed backend layering and component responsibilities

### 5.1 Layers

| Layer | Components | Responsibility | Rule |
|---|---|---|---|
| API layer | `C-API`, `C-AUTH` | FastAPI routers for M01–M22, Pydantic request/response schemas, role guard per route, WebSocket endpoint | No business logic; no direct MQTT; no raw SQL |
| Application service layer | `C-SVC`, `C-INGEST`, `C-CMD`, `C-IRR`, `C-ALERT`, `C-STATE`, `C-AIREST` | Orchestrate use cases, transaction scope, call domain rules, repositories and integrations | No HTTP request objects; no direct SQL strings |
| Domain layer | `C-DOM`, `C-SAFE` rules | Pure rules: safety interlocks, command state rules, irrigation thresholds/limits, alert cooldown, role and range rules | No I/O (no database, network or framework access) |
| Data access layer | `C-DB` | SQLAlchemy models, sessions, repositories, parameterised queries, migrations, SQLite pragmas | Only layer that opens `C-SQLITE`; no business rules |
| Integrations | `C-MQTT`, `C-WS`, AI HTTP client, `C-FILES` access | MQTT client thread, WebSocket manager, AI service HTTP client, protected file store | Timeouts and error handling; never block the event loop |
| Cross-cutting | `C-OBS` (`C-LOG`, `C-AUDIT`, `C-MON`), `C-AUTH` helpers | Structured logs, audit events, health checks, configuration and security helpers | Logs contain no secrets; audit records are never silently deleted |

### 5.2 Dependency rules

1. `C-API` calls `C-SVC` services only. It never calls `C-MQTT` or `C-BROKER`.
2. `C-SVC` calls `C-DOM` (pure rules) and repositories in `C-DB`.
3. `C-DOM` has no I/O.
4. `C-AIREST` is the only path to the AI service.
5. The AI service never writes `C-SQLITE`.
6. The browser never connects to SQLite or MQTT.
7. A physical command passes `C-AUTH` (role), `C-DOM` (validation, interlocks, replay), `C-CMD` (state), MQTT, then `C-FW` (local validation, limits).
8. Commands and telemetry have one data path for simulator and firmware.

### 5.3 Proposed folder-to-layer mapping

| Layer | Proposed folder under `backend/app/` | Notes |
|---|---|---|
| API | `api/v1/`, `api/v1/endpoints/`, `modules/` | Module packages `m01_auth` … `m22_advisory` are added per phase (NFR-MAINT-02, FT-DOC-11 Section 5) |
| Schemas | `schemas/` | Pydantic request/response models |
| Service | `services/` | `C-SVC` and service modules |
| Domain | `domain/` | `C-DOM` and `C-SAFE` pure rules |
| Data access | `database/`, `models/`, `repositories/`, `migrations/` | SQLAlchemy session, models, repositories, migrations |
| MQTT | `mqtt/` | Paho-MQTT client and handlers |
| Integrations | `integrations/` | WebSocket manager, AI client, file store |
| Cross-cutting | `core/`, `middleware/`, `obs/`, `utils/` | Config, security, permissions, logging, request middleware, audit/health, helpers |
| Tests | `backend/tests/{unit,integration,security,mqtt}/` | pytest layout; no tests written in BE-002 |

Conflict note: FT-DOC-11 uses `app/db/` and `app/modules/`; the batch proposal uses `app/database/` and `api/v1/endpoints/`. This review keeps the batch folder names for database, and adds `modules/`, `domain/`, `integrations/` and `obs/` for architecture alignment. No architecture document is modified.

## 6. Database integration requirements

| Requirement | Rule | Source |
|---|---|---|
| Engine | SQLite only, single file `FarmTwin.db`; no other database | ADR-001, DBR-01 |
| ORM | SQLAlchemy; parameterised queries only; no string-built SQL | DBR-02, SEC-325 |
| Migrations | Controlled, tracked migrations; backup before migration; Alembic proposed as the tool (not named in ADR-001) | DBR-06, NFR-COMP-04, SEC-358 |
| Foreign keys | `PRAGMA foreign_keys=ON` on every connection | DBR-04, SEC-361 |
| Constraints | Unique device ID, unique `command_id`, unique telemetry `msg_id` per device, not-null keys, foreign keys, value checks where possible | DBR-03, SEC-328 |
| Transactions | One transaction per state change; rollback on error | SEC-361 |
| Concurrency | One backend process owns the database (single-writer); WAL journal mode and busy timeout where suitable; read/write concurrency must be tested | DBR-05, SEC-362 |
| Connection lifecycle | Short-lived session per request or handled MQTT message | ARCH-03 |
| Indexes | Planned on device ID plus timestamp for telemetry, commands, alerts and AI results; exact list in Batch 4 | DBR-03 |
| Backup and restore | Backup copy before migrations and before demo; restore tested with recorded evidence; backup protected outside web folders | DBR-07, DBR-10, SEC-330, SEC-358 |
| Integrity | Integrity check after restore and during tests | DBR-10 |
| Retention | Configurable retention and archival policy; deletion needs export or confirmation | DBR-08, NFR-DATA-03, SEC-363 |
| File protection | SQLite file and backups not web-served; access limited to backend process and developer account | SEC-330 |
| Passwords | Never stored in plain text | DBR-09, SEC-301 |
| Large files | Images and model artifacts in protected filesystem storage (`C-FILES`); metadata and references in SQLite | ADR-001 |
| Table schema | **Not yet defined**; Batch 4 database documents are 5 skeleton files of 10; detailed tables are not approved | See ACF-03 |
| This batch (BE-002) | Create no tables, no migration files, no migration configuration | Batch scope |

SQLite limits that must be tested and not assumed: simultaneous writers, sustained telemetry insert rate, database size for demo history, backup/restore time and WAL behaviour under concurrent API reads.

## 7. API architecture requirements

| Requirement | Rule | Status / source |
|---|---|---|
| Framework | FastAPI; OpenAPI documentation generated by FastAPI | Approved baseline |
| Base path and versioning | Versioned REST API (`/api/v1/...` proposed) with one router included per module group | Proposed design; exact paths in Batch 4 (FT-DOC-24) |
| Request/response schemas | Pydantic models; validate type, length, range, enum; reject with 4xx and no state change | SEC-326, NFR-SEC-05 |
| Role authorisation | Every protected route checks the required role on the backend; default deny; object-level check for device, alert, result and report | SEC-303, SEC-327, FR-M01-02 |
| Error responses | No stack traces, paths, SQL, secrets or internal identifiers; detail only in server logs | SEC-334 |
| CORS | Restrict to the known dashboard origin; no wildcard origin with credentials | SEC-332 |
| Trusted hosts | Host header validation planned where the backend is reachable on LAN | Proposed design (batch brief security list) |
| Rate limits | Request size and rate limits on API routes, especially login, upload and command routes; values set after measurement | SEC-331 |
| WebSocket | `/ws` endpoint with token before subscription, origin check, device permission check, message size and count limits | SEC-333; DEC-006 pending |
| Health endpoint | `GET /health` reports database, MQTT broker connection and AI service availability | FR-M18-03 |
| File upload | Content-type check, extension allowlist, size limit, safe stored name, stored outside public folder | SEC-335, NFR-SEC-07 |
| Endpoint contracts | Not fixed yet; `05_Backend_and_API/` has 9 skeleton files of 13; API standards and endpoints come in Batch 4 | ACF-03 |
| This batch (BE-002) | No endpoint, route handler or API logic is implemented | Batch scope |

## 8. Authentication and authorization requirements

| Requirement | Backend rule | Status / source |
|---|---|---|
| Login | Username and password; password verified against stored salted hash; no default password ships | FR-M01-01, SEC-307 |
| Password hashing | Argon2id recommended; bcrypt alternative; decision not yet recorded | **Pending decision (DEC-012)**; DBR-09, SEC-301 |
| Token model | Proposal: multi-user with roles (administrator, operator, viewer), access token and refresh token; JWT | **Pending decision (DEC-007)**; FR-M01-02, NFR-SEC-02 |
| Token lifetime | Short access-token lifetime (proposed 30 minutes, set in config); logout ends session; tokens not in URLs or logs | SEC-302, NFR-SEC-02 |
| Roles | Three roles expected: administrator, operator, viewer; backend enforces on REST and WebSocket; hiding a UI control is not authorisation | FR-M01-02, SEC-303 |
| Privilege escalation | Only an administrator can change roles or enable/disable users or devices; a user cannot change their own role | SEC-304 |
| Privileged actions | Password re-entry or short-lived elevation window for sensitive changes where practical | SEC-305 |
| Failed logins | Delay or lock after repeated failures; log the event | FR-M01-05, SEC-306 |
| Resource-level authorization | A user can read or act only on permitted devices, alerts, results and reports; prevent IDOR | SEC-327, FR-M14-05 |
| Audit | Login success/failure, lockout, logout, role/user change, device enable/disable and settings change are logged | SEC-351 |
| This batch (BE-002) | No authentication code, user account, token logic or credential is created | Batch scope |

## 9. MQTT communication requirements

| Requirement | Backend rule | Status / source |
|---|---|---|
| Broker | Eclipse Mosquitto; local Mosquitto first | Approved stack; broker host DEC-003 pending |
| Client | Paho-MQTT in a background thread beside FastAPI; timeouts; never block the event loop | Approved baseline (ADR-001), ARCH-03 |
| Topic tree | `farmtwin/v1/{device_id}/{telemetry,status,ack,event,cmd}` | Baseline in ARCH-08 and FT-DOC-12; fixed in Batch 4 (FT-DOC-25) |
| Topic version | `v1` matches payload `schema_version`; schema change makes a new version | FR-M12-02 |
| Message types | Telemetry, Command, ACK, Status, Event with fields as listed in ARCH-08 Section 8.2 | Baseline; exact payloads in FT-DOC-25/27 |
| Backend subscriptions | Telemetry, status, ACK, event topics; backend publishes only to command topics | FR-M12-01 |
| Broker credentials | Per-device username and secret; separate backend account; anonymous access disabled; secrets in ignored env file | SEC-308, SEC-314, NFR-SEC-06 |
| Topic ACL | Each device account publishes and subscribes only inside its own `{device_id}` subtree; backend reads all and publishes commands | SEC-309 |
| Command topic | Not retained; commands carry `command_id`, `issued_at`, `expires_at` | SEC-310, SEC-312 |
| Status topic | Retained online/offline; offline via broker last will (QoS 1) | FT-DOC-12 |
| Incoming validation | `C-INGEST` validates schema version, required fields, types, ranges; rejects and logs malformed or unknown-version messages without retry | FR-M12-05, SEC-311 |
| Duplicates | Telemetry dedupe by `msg_id` per device; duplicate ACK ignored; single-use `command_id` | SEC-312, SEC-329 |
| Command ACK and timeout | ACK correlated by `command_id`; on timeout command marked `failed`, stop command published; alert if required | FR-M12-06, FR-M06-03, NFR-REL-03 |
| Device offline | Mark offline after heartbeat or telemetry timeout; raise alert; block actuator commands while offline | FR-M12-04, FR-M02-02, SEC-315 |
| WebSocket broadcast | New telemetry, command state, alert and device-state events sent to connected dashboard clients | FR-M12-07, FR-M03-04 |
| Simulator parity | Simulator uses the same topics, schema, QoS and ACK flow; sends `source: simulated` only; own device ID and credential | FR-M18-01, SEC-343, SEC-344 |
| TLS | TLS for any non-localhost deployment that supports it; localhost development is a recorded limited exception | SEC-313 (`To be verified`) |
| Exact payloads and QoS | Not yet fixed; Batch 4 (FT-DOC-25, FT-DOC-27) | Open item |
| This batch (BE-002) | No MQTT client code, subscription or publisher is implemented | Batch scope |

## 10. Digital Twin integration requirements

| Requirement | Backend rule | Source |
|---|---|---|
| State delivery | The backend pushes snapshot and state events to the browser over WebSocket `/ws`; the Twin reads only server events | FR-M11-02, SEC-342 |
| No position computation | The Twin never computes a position; position comes only from GPS and is shown with accuracy | FT-DOC-09 Section 7, FR-M07-05 |
| Movement state | Movement state (idle, moving, stopped) comes from command/ACK or reported state; wheel rotation is visual only, not odometry | FR-M11-02 |
| Source label | Backend keeps and sends the sender-set source label (`measured` or `simulated`); the browser cannot change it | FR-M11-04, SEC-343 |
| Stale values | When the device goes offline, the Twin keeps the last known value marked as stale; backend marks stale state from timeout | FR-M11-05 |
| Events | `telemetry.update`, `device.status`, `command.update`, `alert.update`, `safety.event`, `ai.result` as baseline in ARCH-08 Section 8.6 | Proposed design |
| Subscription security | WebSocket requires token before subscription, checks origin and device permission | SEC-333 |
| No client-side state writes | No dashboard interface can set a sensor value or device state | SEC-342 |
| Detail location | Digital Twin architecture and scene detail are Batch 6 (FT-DOC-13), placement DEC-001 pending | Open item |
| This batch (BE-002) | No WebSocket endpoint or Twin data code is implemented | Batch scope |

## 11. AI integration requirements

| Requirement | Backend rule | Source |
|---|---|---|
| Integration path | `C-AIREST` in the backend is the only caller of the local AI service (`farmtwin-ai`, localhost:8001) over HTTP with `FT_AI_TOKEN` | AR-04, DEC-009 pending |
| Endpoint groups (proposed) | `/v1/disease/predict`, `/v1/pest/detect`, `/v1/deficiency/predict`, `/v1/fertilizer/recommend`, `/v1/advisory/query` | ARCH-03, FT-DOC-11 Section 9 |
| Response contract | Label or detections, confidence, abstain flag, abstain reason, model name and version, limitation text | FR-M19-03/04, FR-M20-04/05, FR-M21-04/05 |
| Upload security | Check file type by content, extension allowlist, size limit, safe stored name, store outside public web folder; reject and log invalid files | SEC-335, NFR-SEC-07 |
| File storage | Image file in `C-FILES`; metadata and reference in SQLite; EXIF location removed where tools permit | ADR-001, SEC-348 |
| Result storage | Backend stores each result with task, image reference, output, confidence, abstain flag, model name/version and UTC timestamp | FR-M19-04, NFR-DATA-04 |
| AI service boundary | AI service never writes the database; only `C-AIREST` stores results | AR-04 |
| Safety boundary | AI predictions never trigger motors, pump or chemical treatment; advisory comes only from verified stored entries with citation | SEC-340, FR-M22-02..05 |
| Fertilizer input | Structured input required: crop (seven approved), growth stage from crop profile, soil test values (at least pH and N-P-K; optional fields per OQ-003); reject crop name alone and list missing fields | FR-M21-02/03, ASM-014 |
| Fertilizer rules | Deterministic rule set; result includes inputs, units, rule set or model version and plain-text reasoning | FR-M21-04 |
| Advisory | Read-only knowledge base keyed by crop, issue type and issue name; if no verified entry, return "verified guidance not available" | FR-M22-01..04 |
| Human correction | Operator can record a human confirmation or correction for an AI result | FR-M19-06 |
| Failure behaviour | AI service down or timeout returns 503 with clear message; no partial result stored; abstain is a valid result, not an error | ARCH-07 Section 8.7 |
| Pending items | Training framework DEC-002 pending; inference location DEC-009 pending; growth stage list OQ-002, soil fields OQ-003; detailed AI docs Batch 6 (FT-DOC-14, 36..43) | Open items |
| This batch (BE-002) | No AI client, upload handler, model or rule is implemented | Batch scope |

## 12. Safety and fault management requirements

| Layer | Backend and system rule | Source |
|---|---|---|
| L1 – Physical | Latching emergency stop cuts actuator power in hardware; master battery disconnect; fuses | HR-02, HR-03, SEC-320 |
| L2 – Firmware | Obstacle stop, low-battery stop, tank-empty pump block, command timeout stop, deadman timeout on link loss, no auto-resume | SEC-319..322, FR-M17-04/05 |
| L3 – Backend | Interlocks checked before any actuator command is published: E-stop active, device offline, battery low, obstacle, tank low, command expiry/replay, one active movement command | FR-M17-02, FR-M06-02/05, FR-M08-03/06, FR-M10-04 |
| L4 – Presentation | E-stop and fault state visible; unsafe controls disabled with a visible reason; server events drive state | SEC-342, FT-DOC-09 Section 8 |
| Command state machine | `pending` → `sent` → `acknowledged` / `rejected` / `failed`; safety stop gives `stopped_safety`; changes only on publish, ACK, timeout or safety stop | ARCH-03 Section 8.1, FR-M06-06 |
| Timeout handling | No ACK before timeout: state `failed`, publish stop command, alert if required; late or duplicate ACK ignored | NFR-REL-03, SEC-312 |
| No auto-retry | No automatic retry or auto-resume of physical commands; stop is the safe state; resume needs on-site reset and explicit operator command | SEC-315, SEC-322 |
| E-stop state | Backend records E-stop state reported by the device, shows it and blocks unsafe commands | FR-M17-01 |
| Fault codes | Store fault codes reported by the device and show them with a short explanation | FR-M17-03 |
| Safety log | Log every safety event with type, device ID and UTC timestamp; included in backups | FR-M17-06, SEC-354 |
| Hardware limits | GPIO, thresholds, motor current and battery limits are `To be verified` (Batch 5); no hardware is purchased | ASM-003, OQ-005..007 |
| This batch (BE-002) | No safety rule, command service or interlock logic is implemented | Batch scope |

## 13. Security requirements and control mapping approach

### 13.1 Baseline and current limit

The mandatory security baseline is the FarmTwin Universal Software Security Framework V1.0 (SEC-001..SEC-300 across 25 categories) plus FarmTwin additions SEC-301..SEC-363. The baseline checklist text is not in the repository (**BLK-01**). `01_UNIVERSAL_SECURITY_CHECKLIST.md` is a placeholder and `03_SECURITY_CONTROL_REGISTER.csv` has a header row only. Therefore a full mapping of all 300 controls is **not possible yet**. SEC-301..SEC-363 requirements are available in `02_FARMTWIN_SECURITY_REQUIREMENTS.md`.

Mapping approach:

1. Record each backend control against component (`C-*`), layer, module (Mxx), requirement ID and test ID.
2. Use SEC-301..SEC-363 for FarmTwin-specific backend controls now; add SEC-001..SEC-300 rows when BLK-01 is resolved.
3. Every control starts as `NOT STARTED`. Do not mark any control `VERIFIED PASS` without implementation and recorded test evidence.
4. Automated scan results are evidence, not proof that no vulnerability exists.
5. The register is maintained in `15_Security_and_Privacy/`; the tracker in `docs/backend/` references it and does not duplicate it.

### 13.2 Backend security review checklist

| Area | Backend requirement | Controls (planned) | Status |
|---|---|---|---|
| Authentication and password security | Salted hash only; Argon2id recommended (DEC-012 pending); no default password; delay/lock on repeated failures | SEC-301, SEC-306, SEC-307, DBR-09 | Proposed design; NOT STARTED |
| Role and resource authorization | Backend role check on every protected REST route and WebSocket action; object-level access checks; default deny | SEC-303, SEC-304, SEC-327 | Proposed design; NOT STARTED |
| API input validation | Pydantic schemas for type, length, range, enum; 4xx with no state change; MQTT payload schema validation | SEC-311, SEC-326 | Proposed design; NOT STARTED |
| SQL injection prevention | SQLAlchemy parameterised queries only; no raw string-built SQL | SEC-325 | Proposed design; NOT STARTED |
| Session and token management | Short-lived access token; logout ends session; tokens not in URLs or logs | SEC-302, SEC-352 | Proposed design; NOT STARTED |
| Rate limiting | Request size and rate limits on API routes (login, upload, command); values set after measurement | SEC-331 | Proposed design; NOT STARTED |
| CORS and trusted host | CORS restricted to the dashboard origin; no wildcard with credentials; trusted host validation where LAN is used | SEC-332, batch brief | Proposed design; NOT STARTED |
| Secure MQTT communication | Per-device credentials, anonymous disabled, topic ACL, non-retained command topic, TLS where supported | SEC-308..313, SEC-316 | Proposed design; TLS `To be verified` |
| Sensitive configuration management | Ignored env file and broker password file; no secrets in code, docs, logs or frontend; secret scan | SEC-314, SEC-355, SEC-352 | Proposed design; NOT STARTED |
| File upload security | Content-type check, extension allowlist, size limit, safe stored name, stored outside public folder | SEC-335, SEC-341 | Proposed design; NOT STARTED |
| Audit logging | Login, role/user change, device change, command refusal, settings change and safety events logged; no secrets in logs | SEC-351, SEC-352, SEC-354 | Proposed design; NOT STARTED |
| SQLite database protection and backup | File and backups outside web-served folders; foreign keys on; constraints; SQLAlchemy; backup before migration and demo; restore test | SEC-328, SEC-330, SEC-358, SEC-361..363 | Proposed design; NOT STARTED |
| Error handling without leaking secrets | Generic external error; detail only in server logs; no stack traces, paths, SQL or internal IDs | SEC-334 | Proposed design; NOT STARTED |
| Robot command authorization | Role check, interlock check, replay protection, one active movement command, no auto-retry | SEC-312, SEC-315, SEC-345 | Proposed design; NOT STARTED |
| Emergency stop and safety-state handling | Store E-stop state; block actuator commands; no auto-resume; local safety independent of backend | SEC-320..322, FR-M17-01/02/05 | Approved baseline rule; NOT STARTED |
| WebSocket security | Token before subscription, origin check, device permission check, message size and count limits | SEC-333 | Proposed design; NOT STARTED |
| Dependencies and tools | Pin dependencies; run Gitleaks, Bandit, pip-audit and npm audit; OWASP ZAP baseline on localhost | SEC-355..357, DEC-013 pending | Proposed design; NOT STARTED |

## 14. Existing architectural conflicts

| ID | Conflict or gap | Evidence | Effect on backend | Handling in this batch |
|---|---|---|---|---|
| ACF-01 | Batch 3 architecture documents are `Draft – for review`; no Batch 3 approval record exists | `12_Batch_3_Review_Report.md`, ARCH document headers | Backend coding must not claim Batch 3 approval; architecture may still change | BE-001 and BE-002 only create docs and empty folders; no approval claim |
| ACF-02 | FT-PM-01 records Batch 2 as approved, but FT-DOC-07 header shows `Draft – for review` | FT-PM-01 Section 5 vs FT-DOC-07 header | Requirement approval status is ambiguous | Recorded; requirement IDs are used as written; owner to confirm status |
| ACF-03 | Backend API and database contracts are not fixed: `05_Backend_and_API/` has 9 skeleton files of 13; `04_Database_Design/` has 5 skeletons of 10 | Folder inspection | Endpoints, request/response schemas, tables and migrations cannot be finalized yet | BE-002 creates only folders; BE-003+ contract work waits for Batch 4 decisions |
| ACF-04 | Existing empty folders `backend/routes/` and `backend/services/` differ from the proposed `backend/app/api/` and `backend/app/services/` | `find backend` shows only `routes` and `services` | Duplicate/confusing structure if ignored | Existing folders are preserved untouched; noted in `backend/README.md`; no files added to them |
| ACF-05 | NFR-MAINT-02 requires code folders map one-to-one to module IDs M01–M22; FT-DOC-11 proposes `modules/m01_auth` …; the batch proposal uses one generic `endpoints/` folder | FT-DOC-07 NFR-MAINT-02, FT-DOC-11 Section 5 | Module routers need one folder per module | `backend/app/modules/__init__.py` created as the module package home; per-module folders added per phase |
| ACF-06 | Folder name difference: FT-DOC-11 and ARCH-03 use `app/db/`; batch proposal uses `app/database/` | ARCH-03, FT-DOC-11 Section 6 | Small path mismatch | `app/database/` used per batch; mapping recorded here; no architecture doc changed |
| ACF-07 | Several working docs still contain stale text saying DEC-014 is open ("until the owner approves a merge") | e.g. `05_Backend_and_API/06_Authentication_API.md`; earlier issue IC-02 | Confusing references in future API docs | Not edited in this batch; recorded for the UI/UX and Batch 4 doc work |
| ACF-08 | Security baseline of 300 controls is not mapped (BLK-01); control register CSV has 0 rows | `15_Security_and_Privacy/01`, `03` | Cannot produce complete control-to-backend mapping | Mapping approach defined (Section 13); SEC-301..363 used; no control claimed verified |
| ACF-09 | Digital Twin, AI/ML and hardware detail are not written yet (Batch 6, Batch 5; DEC-001 pending) | `10_Digital_Twin/`, `11_AI_and_Machine_Learning/`, Batch 5 docs mostly skeletons | Backend integration detail beyond Batch 3 architecture is limited | Backend rules taken from ARCH-01..10 and FT-DOC-07 only; no invented detail |
| ACF-10 | Alembic is not named in ADR-001; ADR-001 only requires a controlled migration process | ADR-001, DBR-06 | Migration tool choice is not formally approved | Alembic recorded as a proposal consistent with DBR-06; no migration config in BE-002 |
| ACF-11 | Empty root folders `database/`, `tests/`, `esp32/`, `frontend/{assets,css,js}` exist beside backend-specific paths | Project root inspection | Possible ambiguity on where backend tests and database live | Existing folders preserved; backend tests go in `backend/tests/`; DB path set by `FT_DB_URL` |
| ACF-12 | FR-M18-01/M18-04 and FR-M12-01 require a simulator, but the simulator has no module folder in the backend structure | FT-DOC-11 Section 5 (`simulator/` at repo root) | Simulator placement outside `backend/app/` | No simulator code in BE-002; note it stays at repo root in a later task |

No technology-stack conflict was found: active design text uses only Python, FastAPI, SQLite only, SQLAlchemy, MQTT, Mosquitto, Paho-MQTT, Next.js/React/TypeScript/CSS, Three.js, Chart.js, Leaflet, ESP32 Arduino framework and Python/Colab AI. Other databases appear only as exclusions.

## 15. Unresolved decisions

All decisions below are `Pending decision` in FT-PM-03 unless stated. No approval is invented or changed in this batch.

| ID | Question | Current recommendation | Backend impact | Blocks BE-002? |
|---|---|---|---|---|
| DEC-001 | Batch placement of FT-DOC-13 (Digital Twin) and FT-DOC-14 (AI/ML) | Batch 6 | Limits backend detail for M11 and M19–M22 | No |
| DEC-002 | Deep-learning framework | PyTorch | AI service model runtime; `C-AIREST` response wrapper detail | No (future AI task) |
| DEC-003 | MQTT broker location for development | Local Mosquitto | Broker connection configuration and deployment | No |
| DEC-005 | Sensor telemetry source before hardware arrives | Python MQTT simulator with same schema | Simulator task and tests | No |
| DEC-006 | WebSocket transport | FastAPI native WebSocket `/ws` | `C-WS` implementation and route path | No (future WebSocket task) |
| DEC-007 | User authentication method | Multi-user with roles (administrator, operator, viewer), access and refresh tokens | `C-AUTH`, role checks, permission tests, UI views | No (future M01 task); prevents final login design |
| DEC-008 | Frontend delivery for the Next.js app | Static export served by FastAPI (port 8000); Next.js server on 3000 alternative | Backend static serving, CORS origin, port use | No (future serving task); affects deployment and CORS config |
| DEC-009 | AI inference location | Local inference service on localhost:8001 | `C-AIREST` URL/timeout and deployment | No (future AI task) |
| DEC-010 | Hardware purchase trigger | After PH-09 | Hardware limits remain provisional | No |
| DEC-011 | Link between `10_Security/` and `15_Security_and_Privacy/` | `15_Security_and_Privacy/` is the working set | Which security docs are cited | No |
| DEC-012 | Password hash function | Argon2id via `argon2-cffi`; bcrypt alternative | `C-AUTH` login and hash verification | No (future M01 task); blocks password implementation |
| DEC-013 | Security tool set and scan timing | Gitleaks, Bandit, pip-audit, npm audit; OWASP ZAP baseline on localhost at PH-06, PH-09, PH-14 | CI/manual scan tasks and evidence reports | No (future testing tasks) |
| OQ-002 | Growth stage list per crop | Open | M21 fertilizer validation and crop profiles | No |
| OQ-003 | Accepted soil-test parameters | Open | M21 input schema | No |
| OQ-011 | Number of users and roles for demo | Open | Auth seeding and permission tests (no accounts created in this batch) | No |

Decisions in force: ADR-001 (technology stack, SQLite only, closes DEC-004) and DEC-014 (numbered documentation tree is the working structure). Both are approved 2026-12-21.

## 16. Dependencies and implementation risks

### 16.1 Dependencies

| Dependency | Needed for | Status |
|---|---|---|
| Python runtime and pinned packages (FastAPI, SQLAlchemy, Pydantic, Paho-MQTT, pytest, Alembic if approved) | Backend foundation and later tasks | Not installed in BE-002; `requirements.txt` empty |
| Batch 4 database design (table dictionary, constraints, indexes, API standards and endpoint docs) | Models, migrations, endpoints | Not written (skeletons) |
| DEC-007 and DEC-012 | Authentication and role implementation | Pending decision |
| DEC-006 | WebSocket implementation | Pending decision |
| DEC-008 | Serving and CORS configuration | Pending decision |
| DEC-003 and Mosquitto setup | MQTT integration | Pending decision; not installed |
| DEC-009 and AI service design (Batch 6) | AI integration | Pending decision |
| Local hardware (ESP32, sensors, actuators) | Real telemetry and safety tests | Not purchased (DEC-010) |
| Security baseline checklist text (BLK-01) | Full 300-control mapping | Blocked |
| Batch 7 test plans and test case IDs (`TC-...`) | Test evidence | Not written |

### 16.2 Implementation risks

| ID | Risk | Likelihood / impact | Mitigation |
|---|---|---|---|
| BR-001 | Implementation starts while Batch 3 docs are not approved | Medium / Medium | Keep code changes aligned to ARCH-01..10; re-check after owner approval; no scope expansion |
| BR-002 | Endpoints and database schema are undefined; coding them early causes rework | High / Medium | Wait for Batch 4 contracts before models and routes; BE-002 creates structure only |
| BR-003 | Pending decisions DEC-007, DEC-012 and DEC-006 block auth and WebSocket implementation | Medium / Medium | Record as blockers; do not guess option; keep structure neutral |
| BR-004 | SQLite concurrency or volume issues under telemetry plus API load | Medium / High | Single-writer design; WAL and busy timeout; test read/write concurrency (SEC-362) |
| BR-005 | Password or token handling errors | Low / High | Use approved hashing and token design after decision; security tests; secret scans |
| BR-006 | Command path bypass creates unsafe actuator action | Low / High | Enforce AR-02 chain in design and tests; backend interlocks as second layer; firmware safety independent |
| BR-007 | Leaking secrets in `.env`, logs, docs or commits | Medium / High | Ignored `.env`, `.env.example` placeholders only, secret scan (Gitleaks) before phase exit |
| BR-008 | Full 300-control mapping not possible (BLK-01) | High / Medium | Use SEC-301..363 now; keep register blocked; do not claim verified |
| BR-009 | 8 GB laptop memory limit for backend plus broker, AI service and frontend | Medium / Medium | Measure memory in PH-02/PH-03; keep single process; no extra Node server if DEC-008 option (b) |
| BR-010 | Migration tool choice (Alembic) not formally approved | Low / Low | Treat as proposal consistent with DBR-06; do not create migrations in BE-002 |
| BR-011 | Existing empty folders create structure confusion | Low / Low | Preserve and document; decide in the next backend task whether to retire them |
| BR-012 | Hard-coded thresholds or secrets as implementation starts | Medium / Medium | Config via env and settings table; thresholds from database (NFR-MAINT-04) |
| BR-013 | AI output treated as diagnosis or actuator input | Low / High | Advisory labels, abstain, no actuator path; tests ST-AI-04 |

## 17. Recommended backend implementation sequence

Proposed sequence for later backend tasks (not started; depends on owner approval and Batch 4 contracts):

| Order | Task focus | Key prerequisites | Notes |
|---|---|---|---|
| BE-001 | Architecture and requirements review | Approved docs available | This document |
| BE-002 | Backend directory structure | BE-001 | This batch; no code |
| BE-003 | Core configuration, security helpers, logging setup | DEC-012, DEC-013, project conventions | Config from env; no secrets in code |
| BE-004 | SQLite connection, SQLAlchemy base and models | Batch 4 database design approved | Foreign keys on; WAL/busy timeout test plan; Alembic after approval |
| BE-005 | API base router, health endpoint, error handling | API standards (Batch 4) | `/health` per FR-M18-03; safe error format |
| BE-006 | M01 authentication and M02 device management | DEC-007, DEC-012 | First protected routes and role checks |
| BE-007 | MQTT client and telemetry ingest with simulator parity | DEC-003, DEC-005, MQTT schema (Batch 4) | Validation, dedupe, source labels, offline detection |
| BE-008 | Command service, safety interlocks, ACK/timeout flow | Simulator and device tests | One active movement command; no auto-retry; no auto-resume |
| BE-009 | Irrigation rules, alerts, live state store and WebSocket | DEC-006 | Irrigation limits, cooldown, permission-limited subscriptions |
| BE-010 | AI bridge, upload handling and AI service integration | DEC-009 and AI design (Batch 6) | Upload checks, result metadata, abstain, advisory only |
| BE-011 | History, reports and export | Index strategy approved | Source labels and UTC timestamps in exports |
| BE-012 | Settings, crop profiles, audit log completion and security tests | Batch 7 test plans and DEC-013 | Evidence recorded; no control marked verified before tests |

Rules for all later tasks: follow the layering in Section 5; keep SQLite as the only database; update the backend tracker; add test evidence before `VERIFIED PASS`; do not add modules, databases or infrastructure without owner approval.

## 18. Review conclusion and approval status

| Check | Result |
|---|---|
| Approved technology stack matches the batch stack | Yes – consistent with ADR-001; Alembic recorded as proposal consistent with DBR-06; pytest and OpenAPI consistent with requirements |
| All 22 modules considered | Yes – Section 4 lists backend responsibility, components, requirements and phase for M01–M22 |
| Unresolved decisions documented | Yes – DEC-001..DEC-013 and relevant OQs; no decision changed |
| Architecture rules and trust boundaries considered | Yes – AR-01..AR-10, backend layers, safety layers, security checklist |
| Scope preserved (no module, database, hardware or crop expansion) | Yes – 22 modules, 7 crops, SQLite only |
| Conflicts recorded without silently editing architecture docs | Yes – Section 14; no existing document modified |
| Security controls claimed verified | No – all `NOT STARTED`; BLK-01 limits 300-control mapping |
| Batch 3 claimed approved | No – no approval record exists; this review does not approve it |

### Review status

- **BE-001 document status:** `Draft – for review`.
- **Owner approval of BE-001 / Batch 3:** not recorded. Implementation of BE-003 and later tasks should wait for owner review and for the Batch 4 API and database contracts.
- **No architectural decision was silently made or modified.**
- **No batch 4, code, migration, dependency install or hardware work was started in BE-001.**

## 19. References

| Reference | Path |
|---|---|
| Architecture overview | `docs/02_System_Architecture/01_System_Architecture_Overview.md` |
| High-level architecture | `docs/02_System_Architecture/02_High_Level_Architecture.md` |
| Low-level architecture | `docs/02_System_Architecture/03_Low_Level_Architecture.md` |
| Technology stack | `docs/02_System_Architecture/04_Technology_Stack.md` |
| Architecture decision records | `docs/02_System_Architecture/05_Architecture_Decision_Records.md` |
| Component architecture | `docs/02_System_Architecture/06_Component_Architecture.md` |
| Data flow architecture | `docs/02_System_Architecture/07_Data_Flow_Architecture.md` |
| Communication architecture | `docs/02_System_Architecture/08_Communication_Architecture.md` |
| Deployment architecture | `docs/02_System_Architecture/09_Deployment_Architecture.md` |
| Requirements specification | `docs/02_Requirements/FT-DOC-07_Requirements_Specification.md` |
| Technology stack decision | `docs/03_System_Architecture/ADR-001-Technology-Stack.md` |
| Decision register | `docs/00_Project_Management/FT-PM-03_Decision_Register.md` |
| Assumptions register | `docs/00_Project_Management/FT-PM-04_Assumptions_Register.md` |
| Batch 3 review report | `docs/00_Project_Management/12_Batch_3_Review_Report.md` |
| FarmTwin security requirements | `docs/15_Security_and_Privacy/02_FARMTWIN_SECURITY_REQUIREMENTS.md` |
| Threat model | `docs/15_Security_and_Privacy/04_THREAT_MODEL.md` |
| Security architecture | `docs/15_Security_and_Privacy/05_SECURITY_ARCHITECTURE.md` |
| Backend/API docs | `docs/05_Backend_and_API/` |
| Database design docs | `docs/04_Database_Design/` |
| Backend development tracker | `docs/backend/Backend_Development_Tracker.md` |

