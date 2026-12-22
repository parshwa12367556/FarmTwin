# Component Architecture

| Field | Value |
|---|---|
| Document ID | PLAN-ARCH-06 |
| Title | Component Architecture |
| Version | 0.3.0 |
| Status | Draft – for review |
| Date | 2026-12-22 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-09, FT-DOC-11, FT-DOC-19 (DEC-014) |
| 0.3.0 | 2026-12-22 | Developer | Expanded to full Batch 3 component catalogue: all 15 logical components, boundaries, interfaces, dependencies, failure behaviour, assumptions, acceptance criteria |

## 1. Purpose

This document defines every FarmTwin component, its boundary, what it owns, what it may call and how it fails. It uses the component IDs from FT-DOC-09 and adds the missing Batch 3 components. It is the reference for `03_Low_Level_Architecture.md` and `07_Data_Flow_Architecture.md`.

All new items are `Proposed design`. No code exists. Nothing is `Implemented` or `Tested`.

## 2. Scope

In scope: the 15 logical components required for Batch 3, the existing component IDs (`C-FW` to `C-COLAB`), new component IDs, boundaries, responsibilities, interfaces, data ownership and failure behaviour.

Out of scope: internal class design (ARCH-03), API/MQTT payload details (Batch 4), hardware circuits (Batch 5), Digital Twin and AI model internals (Batch 6).

## 3. Design overview

### 3.1 Component ID rules

- Existing IDs from FT-DOC-09 keep their meaning: `C-FW`, `C-SIM`, `C-BROKER`, `C-MQTT`, `C-INGEST`, `C-CMD`, `C-IRR`, `C-SAFE`, `C-ALERT`, `C-STATE`, `C-WS`, `C-AUTH`, `C-API`, `C-DB`, `C-AIREST`, `C-AISERV`, `C-FERT`, `C-KB`, `C-MODELS`, `C-WEB`, `C-DT`, `C-MAP`, `C-CH`, `C-COLAB`.
- New IDs added in this Batch 3 review are `Proposed design`:

| New ID | Name | Logical component (LC) |
|---|---|---|
| `C-RC` | React component layer | LC-02 |
| `C-SVC` | Application service layer | LC-04 |
| `C-DOM` | Domain and business logic layer (rules; `C-SAFE` rules live here) | LC-05 |
| `C-SQLITE` | SQLite database file `FarmTwin.db` | LC-07 |
| `C-FILES` | Protected file storage for images, model and KB files | LC-14 |
| `C-OBS` | Logging, monitoring and security components (`C-LOG`, `C-AUDIT`, `C-MON`) | LC-15 |
| `C-SENSE` | Sensor subsystem (hardware) | LC-11 |
| `C-ACT` | Actuator subsystem and emergency stop (hardware) | LC-11 |

### 3.2 Logical component mapping

| LC | Logical component | Component IDs | Zone |
|---|---|---|---|
| LC-01 | Next.js frontend | `C-WEB` | Presentation |
| LC-02 | React component layer | `C-RC`, `C-MAP`, `C-CH` | Presentation |
| LC-03 | FastAPI backend | `C-API` | Backend |
| LC-04 | Application service layer | `C-SVC`, `C-INGEST`, `C-CMD`, `C-IRR`, `C-ALERT`, `C-STATE`, `C-AIREST` | Backend |
| LC-05 | Domain/business logic layer | `C-DOM`, `C-SAFE` (rules) | Backend |
| LC-06 | SQLAlchemy data access layer | `C-DB` | Backend |
| LC-07 | SQLite database | `C-SQLITE` | Backend file |
| LC-08 | MQTT communication service | `C-MQTT` | Backend |
| LC-09 | Mosquitto broker | `C-BROKER` | Communication |
| LC-10 | ESP32 firmware | `C-FW` | Edge |
| LC-11 | Sensor and actuator subsystem | `C-SENSE`, `C-ACT` | Edge (hardware) |
| LC-12 | Three.js Digital Twin | `C-DT` | Presentation |
| LC-13 | AI inference and advisory services | `C-AIREST`, `C-AISERV`, `C-FERT`, `C-KB`, `C-MODELS` | AI bridge + AI zone |
| LC-14 | File storage for permitted image/model artifacts | `C-FILES` | Backend/AI local folder |
| LC-15 | Logging, monitoring and security components | `C-OBS` (`C-LOG`, `C-AUDIT`, `C-MON`), `C-AUTH` | Backend |

Component interaction diagrams: Figure PLAN-ARCH-02-1 (`docs/diagrams/PLAN-ARCH-02_Fig-1.mmd`), Figure PLAN-ARCH-03-1 (`docs/diagrams/PLAN-ARCH-03_Fig-1.mmd`) and Figure FT-DOC-19-1 (`docs/diagrams/FT-DOC-19_Fig-1.mmd`).

## 4. Component responsibilities

### 4.1 Presentation components

| Component | Responsibility | Boundary (must not) | Owns |
|---|---|---|---|
| `C-WEB` | Next.js app shell, routing, layout, login state, navigation, one shared store wiring | Must not open SQLite; must not connect to MQTT; must not make safety decisions; must not hide data that backend should protect | UI session view |
| `C-RC` | React panels, forms, tables, status chips, banners, modals, loading/empty/error states | Must not treat visibility as authorisation; must not show local optimistic command state as acknowledged | Display state |
| `C-DT` | Three.js rover model and state indicators from server events | Must not compute position; must not set device state; must not show simulated data as measured; wheel rotation is visual only | Scene state |
| `C-MAP` | Leaflet map, GPS marker, accuracy circle, track polyline | Must not request or cache tiles from a CDN; must not show accuracy as precision | Map view state |
| `C-CH` | Chart.js time-series, min/max/avg from historical API | Must not edit stored data; must not hide source labels | Chart view state |

### 4.2 Backend components

| Component | Responsibility | Boundary (must not) | Owns |
|---|---|---|---|
| `C-API` | REST routers for M01–M22, request/response schemas, role guard per route, WebSocket endpoint | Must not contain domain rules; must not call `C-MQTT` or build SQL | HTTP contract |
| `C-AUTH` | Login, token issue and verify, role check, failed-login delay/lock | Must not store plain passwords; must not rely on UI state | Session token rules; user role checks |
| `C-SVC` | Use-case orchestration, transaction scope, calling `C-DOM` and repositories and integrations | Must not touch HTTP objects; must not do business logic inline | Use-case flow |
| `C-INGEST` | Validate MQTT telemetry, deduplicate, store with source label, update state, call alert and irrigation | Must not change measured values; must not accept unknown schema | Telemetry record flow |
| `C-CMD` | Create command, check role/domain rules, publish, track ACK and timeout, publish stop on timeout | Must not mark `sent` as done; must not send a command twice; no automatic retry of a physical command | Command state |
| `C-IRR` | Threshold and manual irrigation decisions with run-time, tank and mode limits | Must not bypass `C-SAFE`; must not resume automatically after a stop | Irrigation decision records |
| `C-ALERT` | Threshold, fault and safety alerts with cooldown and open/acknowledged/cleared state | Must not hide safety events; must not alert from untrusted unvalidated values | Alert records |
| `C-STATE` | In-memory latest snapshot per device; reload latest stored values on restart | Must not be the permanent record; must not be edited by the browser | Snapshot cache |
| `C-WS` | Authenticate WebSocket, check device permission, broadcast state/command/alert/AI events | Must not subscribe a client to an unauthorised device; must not accept unauthenticated events | Connected client list |
| `C-MQTT` | Paho client thread: subscribe, route payloads, publish commands, reconnect with backoff | Must not block the event loop; must not publish outside allowed topic rules | Broker connection state |
| `C-DOM` / `C-SAFE` rules | Pure safety interlocks, command state rules, irrigation thresholds/limits, alert cooldown, role and range rules | Must not perform I/O (no DB, no network) | Rule definitions and thresholds logic |
| `C-DB` | SQLAlchemy models, sessions, repositories, parameterised queries, migrations, SQLite pragmas | Must not contain business rules; must not be called by the browser | Schema and data access |
| `C-SQLITE` | Single SQLite database file `FarmTwin.db` | Must not be web-served; must not be opened by AI service or firmware | All application data |
| `C-AIREST` | Validate AI input, call AI service with timeout and token, validate output, store result with model version, confidence and abstain flag | Must not let AI service write the database; must not create actuator commands from AI output | Stored AI result records |
| `C-OBS` (`C-LOG`, `C-AUDIT`, `C-MON`) | Structured operational logs, security/audit event records, health checks for database, broker and AI | Must not log passwords, tokens or secrets; audit records cannot be silently deleted | Log and audit records; health state |
| `C-FILES` | Protected local storage of uploaded images, model files and KB files | Must not be web-served; must not allow path traversal; must not store metadata only in files | File artifacts; metadata references in `C-SQLITE` |

### 4.3 AI service components

| Component | Responsibility | Boundary (must not) | Owns |
|---|---|---|---|
| `C-AISERV` | Image classification/detection with confidence and abstain for M19, M20, M21 image tasks | Must not write DB; must not return a diagnosis without confidence, abstain and limitation text | Inference output |
| `C-FERT` | Deterministic fertilizer rule set using crop, growth stage and required soil fields | Must not guess missing soil data; must not prescribe chemicals | Fertilizer rule set version |
| `C-KB` | Read-only verified advisory entries by crop and issue | Must not generate free text; must not return unverified entries | KB content files |
| `C-MODELS` | Load model files by registered name and version; verify checksum | Must not load unregistered or checksum-failed files | Model registry metadata |

### 4.4 Communication and edge components

| Component | Responsibility | Boundary (must not) | Owns |
|---|---|---|---|
| `C-BROKER` | Authenticate clients, enforce topic ACL, route MQTT messages, publish last will | Must not allow anonymous access; must not expose the command topic as retained | Broker config and password file |
| `C-FW` | Sensor reading, command validation, actuator control, interlocks, deadman timeout, MQTT client, ACK, events | Must not depend on backend for safety; must not auto-resume; must not accept expired or replayed commands | Device local state |
| `C-SENSE` | Physical sensor inputs (soil moisture, pH, air temperature/humidity, rain, GPS, obstacle, tank, flow) | Must not feed above 3.3V to ESP32 pins; no measurement accuracy is claimed yet | Physical measurements |
| `C-ACT` | Motor drivers, pump driver, physical latching emergency stop, fuses, master disconnect | Must not include chemical spray; E-stop must cut actuator power in hardware | Physical actuation and power path |
| `C-SIM` | Python simulator publishing schema-valid telemetry and ACK; fault injection | Must not send `measured`; must not publish to the rover topic | Simulated device state |
| `C-COLAB` | Dataset checks and model training notebooks (offline) | Must not be in the runtime demo path; must not hold runtime secrets | Training notebooks and outputs |

## 5. Technical decisions

| Decision | Choice | Status |
|---|---|---|
| Component model | 15 logical components mapped to `C-*` IDs | Proposed design |
| New component IDs | `C-RC`, `C-SVC`, `C-DOM`, `C-SQLITE`, `C-FILES`, `C-OBS`, `C-SENSE`, `C-ACT` | Proposed design (added in Batch 3 review) |
| Backend structure | Modular monolith; router → service → domain → repository | Proposed design |
| AI service | Separate local process `farmtwin-ai` on localhost:8001 | Proposed design (DEC-009 pending) |
| Plugin isolation | Modules M01–M22 map to folders; a failure in one view does not grant access to another module's data | Proposed design |
| Hardware safety components | E-stop cuts actuator power directly (hardware) | Approved baseline; wiring `Pending decision` (OQ-007) |
| File storage | Protected local folder; metadata in SQLite | Approved baseline (ADR-001) |
| Observability | `C-OBS` in backend; no external monitoring service | Proposed design |

## 6. Dependencies

| Component | Depends on | Required for | If missing |
|---|---|---|---|
| `C-WEB`, `C-RC`, `C-DT`, `C-MAP`, `C-CH` | `C-API`, `C-WS` | Dashboard, Twin, map, charts | UI unavailable; backend and firmware safe |
| `C-API` | `C-SVC`, `C-AUTH`, `C-OBS`, `C-WS` | API routes | API routes fail |
| `C-SVC` | `C-DOM`, `C-DB`, `C-MQTT`, `C-WS`, `C-FILES`, `C-AIREST` | M01–M22 use cases | Affected use case fails |
| `C-AUTH` | `C-DB`, `C-OBS` | Protected routes | Protected routes deny (default deny) |
| `C-INGEST` | `C-DB`, `C-STATE`, `C-ALERT`, `C-IRR` | Telemetry handling | Telemetry rejected and logged |
| `C-CMD` | `C-DOM`, `C-DB`, `C-MQTT`, `C-WS` | Commands | Command fails with clear reason |
| `C-IRR` | `C-DOM`, `C-CMD`, `C-DB` | Automatic irrigation | No automatic pump action |
| `C-ALERT` | `C-DOM`, `C-DB`, `C-WS` | Alerts | Safety alert handling degraded |
| `C-STATE` | `C-DB`, `C-WS` | Live updates | Live state unavailable |
| `C-WS` | `C-AUTH`, `C-STATE` | Live UI | UI shows reconnecting state |
| `C-MQTT` | `C-BROKER` | Device communication | Offline; commands fail clearly |
| `C-DB` | `C-SQLITE` | Persistence | Backend health reports database down |
| `C-AIREST` | `C-AISERV`, `C-DB`, `C-FILES` | M19–M22 | 503 to caller |
| `C-AISERV` | `C-MODELS`, `C-KB`, `C-FILES` | AI requests | AI unavailable |
| `C-FW` | `C-SENSE`, `C-ACT`, `C-BROKER`, power | Field operation | Rover stops safely |
| `C-SENSE`, `C-ACT` | Power, wiring, E-stop | Measurement and actuation | No telemetry or motion |
| `C-SIM` | `C-BROKER` | Tests before hardware | Use recorded fixtures if available |
| `C-OBS` | `C-SQLITE`, logs, health targets | Audit and health | Backend health degraded; no silent skip |
| `C-FILES` | Local protected folder | Images, models, KB | AI upload and model load fail clearly |
| `C-COLAB` | Dataset files, internet (training only) | Model training | No new model version |

## 7. Interfaces

| Component | Inputs | Outputs |
|---|---|---|
| `C-WEB` / `C-RC` | REST responses, WebSocket events | REST requests, WebSocket subscribe messages, file uploads |
| `C-DT` | Snapshot and `telemetry.update`, `command.update`, `safety.event` events | Visual state only |
| `C-MAP` | GPS telemetry records and track data | Map view only |
| `C-CH` | Historical API data | Chart view only |
| `C-API` | HTTP requests, tokens | JSON responses, WebSocket events |
| `C-AUTH` | Credentials, tokens, role requirement | Token, user, allow/deny |
| `C-SVC` | Service calls from API, MQTT adapter and background jobs | Domain decisions, records, events |
| `C-DOM` / `C-SAFE` | Validated values, settings, device state | Allow/refuse with reason, thresholds result |
| `C-DB` | ORM operations | ORM models, query results |
| `C-SQLITE` | SQL transactions | Stored rows |
| `C-MQTT` | MQTT messages from broker | Calls `C-INGEST`, `C-CMD`; publishes commands |
| `C-BROKER` | MQTT CONNECT, PUBLISH, SUBSCRIBE | Routed MQTT messages, last will |
| `C-FW` | Sensor values, MQTT commands | Telemetry, status, ACK, events, actuator control |
| `C-SENSE` | Physical inputs | Sensor signals |
| `C-ACT` | Firmware control signals, power | Motor and pump actuation; E-stop power cut |
| `C-AIREST` | HTTP requests from `C-API` and service calls | AI service HTTP calls; stored result; result events |
| `C-AISERV` | Model files, KB files, image or structured input | Prediction/detection output with confidence, abstain, version |
| `C-FERT` | Crop, growth stage, soil fields | Structured recommendation with rule version |
| `C-KB` | Crop and issue | Verified advisory entry with citation |
| `C-MODELS` | Model name and version, model folder | Loaded model, version and checksum record |
| `C-FILES` | Validated file writes and reads | File reference or error |
| `C-OBS` | Log and audit events, health checks | Log records, audit rows, health response |
| `C-SIM` | Simulator config | MQTT telemetry, status, ACK, injected faults |
| `C-COLAB` | Dataset copy | Model file and metrics |

## 8. Data flow

| Data owner | Data | Stored or held by | Other components can |
|---|---|---|---|
| Device/simulator | Telemetry measurements | `C-SQLITE` (record), `C-STATE` (latest) | Read only; never edit |
| Device | Device online state and safety state | `C-STATE`, `C-SQLITE` | Read only |
| `C-CMD` | Command state | `C-SQLITE`, `C-STATE` | Read; change only through `C-CMD` |
| `C-AUTH` | Users, password hashes, roles | `C-SQLITE` | Read user/role via `C-AUTH` only |
| `C-ALERT` | Alert state | `C-SQLITE` | Read; change through `C-ALERT` |
| `C-AIREST` | AI results, confidence, abstain, model version | `C-SQLITE` | Read via API |
| `C-KB` | Verified advisory entries | `C-FILES` (read only) | Read via `C-KB` |
| `C-MODELS` | Registered model metadata and files | `C-FILES`, `C-SQLITE` | Read via `C-MODELS` |
| `C-FILES` | Uploaded images and artifacts | `C-FILES` filesystem, metadata in `C-SQLITE` | Read via allowed paths only |
| `C-OBS` | Audit and safety logs | `C-SQLITE` or append-only file | Read via API; no silent deletion |
| `C-STATE` | Latest snapshot | Memory, reloaded from `C-SQLITE` | Read via `C-STATE` |

No component other than `C-INGEST`/`C-AIREST`/`C-ALERT`/`C-CMD`/`C-DB` writes to `C-SQLITE`; the write list is fixed per table group in Batch 4. No component writes telemetry values except the sender's own message.

## 9. Security considerations

| Component group | Security rule | Controls |
|---|---|---|
| Presentation (`C-WEB`, `C-RC`, `C-DT`, `C-MAP`, `C-CH`) | No secrets; output escaping; no tracker or CDN; labels from server events | SEC-314, SEC-336, SEC-342..350 |
| API and auth (`C-API`, `C-AUTH`) | Role check per route, validation, generic errors, CORS, rate limits | SEC-301..307, SEC-326, SEC-327, SEC-331, SEC-332, SEC-334 |
| Services and domain (`C-SVC`, `C-DOM`, `C-SAFE`, `C-CMD`, `C-IRR`) | Replay protection, interlocks, single active movement command, no unsafe auto-retry | SEC-312, SEC-315, SEC-345 |
| Data (`C-DB`, `C-SQLITE`) | Parameterised queries, constraints, foreign keys, protected file and backups | SEC-325, SEC-328, SEC-330, SEC-361..363 |
| MQTT and edge (`C-MQTT`, `C-BROKER`, `C-FW`, `C-SENSE`, `C-ACT`) | Per-device credentials, ACL, non-retained commands, firmware validation, E-stop power cut | SEC-308..324 |
| WebSocket (`C-WS`) | Token before subscription, origin check, device permission, limits | SEC-333 |
| AI (`C-AIREST`, `C-AISERV`, `C-FERT`, `C-KB`, `C-MODELS`, `C-FILES`) | Upload validation, registered models, confidence and abstain, no actuator path | SEC-335..341 |
| Observability (`C-OBS`) | Security event logging; no secrets in logs; UTC time | SEC-351, SEC-352, SEC-354 |

## 10. Error and failure handling

| Component | Failure behaviour |
|---|---|
| `C-WEB` / `C-RC` | Show loading, empty, error and reconnecting states; disable unsafe controls with visible reason; never fake state |
| `C-API` | 4xx/5xx with generic message; detail in server log |
| `C-AUTH` | Default deny; token invalid → 401; wrong role → 403; repeated failure → delay or lock |
| `C-DOM` | Return refusal with reason; no side effects |
| `C-SVC` | Roll back transaction on error; return domain error |
| `C-INGEST` | Reject bad or duplicate message; log; no store |
| `C-CMD` | Publish failure or ACK timeout → command `failed`; publish stop on timeout |
| `C-IRR` | Missing settings or unsafe state → no automatic action |
| `C-ALERT` | Preserve safety events even if cooldown active; log failure |
| `C-STATE` | On restart reload latest stored values; if DB unavailable, mark state unavailable |
| `C-WS` | Drop unauthorised client; broadcast failures are logged; client reconnects |
| `C-MQTT` | Reconnect with backoff; health degraded; command publish fails clearly |
| `C-DB` | Roll back; raise database error to service; no partial write |
| `C-AIREST` | Timeout or error → 503; no partial result stored |
| `C-AISERV` | Model load failure → clear error; abstain when input or confidence is not sufficient |
| `C-FW` | Stop actuators on obstacle, low battery, tank empty, timeout or link loss; stay stopped until reset and explicit command |
| `C-SENSE` | Out-of-range reading flagged or rejected; sensor fault event where applicable |
| `C-ACT` | E-stop or master disconnect removes actuator power; no auto-resume |
| `C-OBS` | Log write failure is recorded where possible; health reports degraded; do not hide errors |

## 11. Limitations

1. Component contracts are architecture-level only. Function signatures and payload schemas are fixed in later batches.
2. Hardware components (`C-SENSE`, `C-ACT`) are provisional; board selection, pins, currents and E-stop wiring are `To be verified` (Batch 5).
3. The in-memory `C-STATE` snapshot is lost on backend restart and reloaded from SQLite; live values may be stale until new telemetry arrives.
4. The component list does not add any new product module. Every component maps to M01–M22.
5. AI service components are local only. Cloud inference is not part of the architecture unless DEC-009 changes.
6. Cross-component latency values are not claimed; timing parameters are proposed and `To be verified`.

## 12. Design assumptions

| Assumption | Basis |
|---|---|
| One backend process runs all backend components | AR-04, ARCH-01 |
| One device and one simulator device are sufficient for the demo | ASM-004, scope |
| All hardware components are provisional | ASM-003, hardware not purchased |
| Component IDs from FT-DOC-09 are stable | FT-PM-02 ID rules |
| Every module maps to one or more `C-*` components | FT-DOC-09, Section 10 |

## 13. Acceptance criteria

| ID | Criterion | Verification |
|---|---|---|
| AC-COMP-01 | All 15 logical components have a component mapping and responsibility table | Document review |
| AC-COMP-02 | Every component has a stated boundary and "must not" rules | Review |
| AC-COMP-03 | Dependency table has no forbidden edge (browser → SQLite, AI → SQLite, AI → actuator, API → MQTT direct) | Architecture review |
| AC-COMP-04 | Interface inputs and outputs are listed for every component | Review |
| AC-COMP-05 | Security controls are mapped to component groups; no control claimed verified | Security review |
| AC-COMP-06 | Failure behaviour is defined for every component group | Review |

## 14. References

| Reference | Path |
|---|---|
| System architecture overview | `02_System_Architecture/01_System_Architecture_Overview.md` |
| High-level architecture | `02_System_Architecture/02_High_Level_Architecture.md` |
| Low-level architecture | `02_System_Architecture/03_Low_Level_Architecture.md` |
| Data flow architecture | `02_System_Architecture/07_Data_Flow_Architecture.md` |
| Communication architecture | `02_System_Architecture/08_Communication_Architecture.md` |
| Architecture diagrams | `02_System_Architecture/10_Architecture_Diagrams.md` |
| Source component tables | `docs/03_System_Architecture/FT-DOC-09, FT-DOC-11`, `docs/04_Software_Design/FT-DOC-19_Component_Diagram.md` |
| Threat model | `docs/15_Security_and_Privacy/04_THREAT_MODEL.md` |
| Security architecture | `docs/15_Security_and_Privacy/05_SECURITY_ARCHITECTURE.md` |
| Batch 3 review report | `docs/00_Project_Management/12_Batch_3_Review_Report.md` |

## 15. Status

`Draft – for review`. No part is `Implemented` or `Tested`.
