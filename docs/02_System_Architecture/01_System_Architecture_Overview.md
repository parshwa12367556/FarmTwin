# System Architecture Overview

| Field | Value |
|---|---|
| Document ID | PLAN-ARCH-01 |
| Title | System Architecture Overview |
| Version | 0.3.0 |
| Status | Draft – for review |
| Date | 2026-12-22 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-09 (DEC-014) |
| 0.3.0 | 2026-12-22 | Developer | Expanded to full Batch 3 document: scope, 15 logical components, dependencies, interfaces, data flow, security, failure handling, limitations, assumptions, acceptance criteria, references |

## 1. Purpose

This document gives the top-level system architecture of FarmTwin. It defines the parts, their responsibilities and boundaries, and how they connect. It is the entry point to the Batch 3 architecture set: `02_High_Level_Architecture.md` to `10_Architecture_Diagrams.md`.

All parts are `Proposed design` unless marked `Approved baseline`. No code exists. Nothing is `Implemented` or `Tested`. Hardware is not purchased.

## 2. Scope

In scope:

- The 15 logical components required for Batch 3 (Section 3).
- Separation of frontend presentation, backend business logic, database persistence, device communication, hardware execution, AI inference and Digital Twin visualisation.
- The 22 approved modules (M01–M22) and the seven approved crops (CR-SC, CR-PD, CR-GN, CR-TU, CR-CH, CR-JW, CR-TB).
- Local development on a Windows laptop with 8 GB RAM, and a separate production architecture view.

Out of scope for this document:

- Detailed hardware selection, GPIO, power budget and wiring (Batch 5).
- Detailed database schema, API payloads, MQTT payloads and WebSocket events (Batch 4).
- Digital Twin and AI model detail (Batch 6, DEC-001 pending).
- Any other database besides SQLite. SQLite is the only application database (ADR-001, DBR-01).

## 3. Design overview

### 3.1 Layers

| Layer | Parts | Responsibility |
|---|---|---|
| Field (hardware) | Sensors, motors, pump, power, emergency stop (`C-SENSE`, `C-ACT`) | Physical measurement and safe actuation (FT-DOC-10) |
| Edge firmware | ESP32 firmware `C-FW` | Read sensors, publish telemetry, accept commands, check interlocks, send ACK, publish events |
| Communication | Mosquitto `C-BROKER`, Paho client `C-MQTT`, WebSocket `C-WS` | Move telemetry, commands, ACK and events between device and backend; push live updates to the browser |
| Backend services | FastAPI app: `C-API`, `C-AUTH`, `C-SVC`, `C-DOM`, `C-DB`, `C-MQTT`, `C-WS`, `C-OBS` | Validate, authorise, store, decide, enforce safety, track state, log |
| AI services | `C-AIREST`, `C-AISERV`, `C-FERT`, `C-KB`, `C-MODELS` in the local AI service | Inference with confidence and abstain; fertilizer rules; sourced advisory |
| Presentation | `C-WEB` (Next.js shell), `C-RC` (React components), `C-DT` (Three.js), `C-MAP` (Leaflet), `C-CH` (Chart.js) | Show live state, controls, charts, map and Digital Twin |
| Offline tools | `C-SIM` simulator, `C-COLAB` training notebooks | Simulated telemetry for development; model training |

### 3.2 Hard architectural rules

| ID | Rule |
|---|---|
| AR-01 | The browser never connects to the SQLite database. Only the backend data access layer (`C-DB`) uses SQLAlchemy and SQLite. |
| AR-02 | An untrusted browser command never activates a physical actuator directly. Every physical command passes backend authentication, role authorisation, validation, safety checks (`C-SAFE`), MQTT delivery and device-side validation (`C-FW`). |
| AR-03 | Only the device or the simulator produces telemetry. The backend never edits measured values. Every stored value keeps its source label (`measured` or `simulated`). |
| AR-04 | The AI service never writes the database. Only `C-AIREST` in the backend stores AI results. |
| AR-05 | The AI service and advisory output never command motors, pump or chemical treatment (`SEC-340`). |
| AR-06 | The physical emergency stop and firmware interlocks work without the backend or network (FT-DOC-09, Section 8; HR-02, HR-08). |
| AR-07 | Safety is local first. The backend safety layer repeats the checks as a second layer. Stop is the safe state. No automatic resume (FR-M17-05, SEC-322). |
| AR-08 | Simulated mode cannot silently control the physical rover. The simulator has its own device ID and broker credential; broker ACLs block cross-topic use (`SEC-344`). |
| AR-09 | SQLite is the only application database (ADR-001, DBR-01). MQTT is a communication protocol, not a database. |
| AR-10 | No frontend control can set a sensor value or a device state. State comes only from server events (`SEC-342`). |

| ID | Principle |
|---|---|
| AP-01 | One data path for simulated and real devices (same MQTT schema) |
| AP-02 | Safety is local first; backend repeats interlocks; stop is the safe state |
| AP-03 | Honest labels: measured or simulated; sent, acknowledged or failed |
| AP-04 | Modular monolith backend (FastAPI); separate local AI service |
| AP-05 | Offline-first demo |
| AP-06 | Traceability by ID |
| AP-07 | No unverified claims |
| AP-08 | Local tools on 8 GB RAM |

## 4. Component responsibilities

The 15 logical components required for Batch 3, with their component IDs:

| LC | Logical component | Component IDs | Runs in | Main responsibility | Boundary |
|---|---|---|---|---|---|
| LC-01 | Next.js frontend | `C-WEB` | Next.js app | App shell, routing, server build, one shared store wiring | Presentation only; no database access; no direct MQTT |
| LC-02 | React component layer | `C-RC`, `C-MAP`, `C-CH` | Browser | Reusable panels, forms, status chips, tables, charts, Leaflet map | Receives typed data from the store and API client; renders labels from server events |
| LC-03 | FastAPI backend | `C-API` | `farmtwin-api` process | REST routers for M01–M22, request validation, role checks, WebSocket endpoint | Entry point for browser traffic; calls service layer only |
| LC-04 | Application service layer | `C-SVC` (service coordination), includes `C-INGEST`, `C-CMD`, `C-IRR`, `C-ALERT`, `C-STATE`, `C-AIREST` | `farmtwin-api` process | Orchestrate use cases, transactions, call domain rules, call integrations | No HTTP objects; does not build SQL directly |
| LC-05 | Domain/business logic layer | `C-DOM` (rules used by `C-SAFE`, `C-CMD`, `C-IRR`, `C-ALERT`, `C-AUTH`) | `farmtwin-api` process | Safety interlocks, command state rules, irrigation thresholds and limits, alert cooldown, role rules, validation of physical ranges | Pure rules; no network or database access |
| LC-06 | SQLAlchemy data access layer | `C-DB` | `farmtwin-api` process | ORM models, sessions, repositories, parameterized queries, migrations | Only code that touches SQLite |
| LC-07 | SQLite database | `C-SQLITE` | Local file `FarmTwin.db` | Persist all application data; one writer process | Not web-served; not opened by browser, AI service or firmware |
| LC-08 | MQTT communication service | `C-MQTT` | `farmtwin-api` process | Paho-MQTT client thread: subscribe telemetry/status/ack/event, publish commands | Only path between backend and broker |
| LC-09 | Mosquitto broker | `C-BROKER` | Local process | Authenticate clients, enforce topic ACL, route messages | Localhost in development; LAN only with authentication |
| LC-10 | ESP32 firmware | `C-FW` | Rover ESP32 DevKit V1 | Sensor reading, command validation, interlocks, actuators, MQTT, ACK, events | Runs without backend; safe default is stopped |
| LC-11 | Sensor and actuator subsystem | `C-SENSE`, `C-ACT` | Rover hardware | Sensor measurements, motor drive, pump drive, emergency stop | Physical layer; all ratings provisional (`To be verified`) |
| LC-12 | Three.js Digital Twin | `C-DT` | Browser | Render rover state from server events; visual indicators | Visualisation only; never computes position; never sets state |
| LC-13 | AI inference and advisory services | `C-AIREST` (backend bridge), `C-AISERV`, `C-FERT`, `C-KB`, `C-MODELS` | `farmtwin-ai` process + backend | Image classification/detection with confidence and abstain, rule-based fertilizer advice, sourced advisory | Localhost HTTP only; no DB writes; no actuator path |
| LC-14 | File storage for permitted image/model artifacts | `C-FILES` | Protected local folders | Store uploaded images, model files and KB files; metadata and references in SQLite | Not web-served; validated names and types; metadata stored by `C-DB` |
| LC-15 | Logging, monitoring and security components | `C-OBS` (`C-LOG`, `C-AUDIT`, `C-MON`), `C-AUTH` | `farmtwin-api` process | Security/audit events, operational logs, health checks, authentication and role checks, secret loading | Logs contain no secrets; audit records in SQLite or append-only file |

Component responsibility detail is in `06_Component_Architecture.md`. The existing `C-*` IDs from FT-DOC-09 stay valid. New IDs added in this Batch 3 review (`C-RC`, `C-DOM`, `C-FILES`, `C-OBS` with `C-LOG`, `C-AUDIT`, `C-MON`, `C-SENSE`, `C-ACT`, `C-SQLITE`) are `Proposed design`.

### 4.1 Source-of-truth rules

| Data | Source of truth | Rule |
|---|---|---|
| Sensor reading | Device (measured) or simulator (simulated) | Never changed by backend; stored with source label |
| Device online state | `C-STATE` from heartbeat/LWT | Not set by the user |
| Command state | `C-CMD` | Changes only on publish, ACK, timeout or safety stop |
| Actuator actual state | Device report (measured on hardware) | Command "on" is not proof the pump is on |
| Movement position | GPS report (measured) | Command or ACK is not a position |
| Alert state | `C-ALERT` | Open, acknowledged, cleared |
| AI result | `C-AIREST` + `C-DB` | Includes confidence, abstain, model version |
| Advisory text | `C-KB` | Only stored verified entries, with citation |
| Thresholds/settings | `C-DB` | Edited through `C-API` with validation |
| Digital Twin state | `C-STATE` events | Mirrors reported state; does not measure |

**Estimated vs measured movement.** A movement command and its ACK are evidence of a request and a device reply, not a position. The Digital Twin shows movement state from command/ACK. Position comes only from GPS and is shown with accuracy. Wheel rotation in the 3D view is visual only (FT-DOC-13, Batch 6). No precise rover movement or positioning is claimed without suitable hardware and validated measurement (ASM, Section 12).

## 5. Technical decisions

| Decision | Choice | Status |
|---|---|---|
| Frontend stack | Next.js, React, TypeScript, CSS; Chart.js, Three.js, Leaflet | Approved baseline (ADR-001) |
| Backend stack | Python, FastAPI, SQLAlchemy ORM | Approved baseline (ADR-001) |
| Database | SQLite only, single file `FarmTwin.db`, DBR-01..DBR-10 | Approved baseline (ADR-001, closes DEC-004) |
| IoT | MQTT, Eclipse Mosquitto, Paho-MQTT; WebSocket live updates | Approved baseline; broker host DEC-003 pending; WebSocket transport DEC-006 pending |
| Firmware | ESP32 DevKit V1, Arduino framework | Approved baseline |
| AI | Python, Google Colab training, candidate models per approved AI requirements | Approved baseline; training framework DEC-002 pending; inference location DEC-009 pending |
| Backend style | Modular monolith in one FastAPI process | Proposed design |
| AI service | Separate local FastAPI process on localhost:8001 | Proposed design (DEC-009 pending) |
| Frontend delivery | Next.js server on port 3000 or static export served by FastAPI on port 8000 | Pending decision (DEC-008) |
| Password hashing | Argon2id or bcrypt | Pending decision (DEC-012) |
| Security tools | Gitleaks, Bandit, pip-audit, npm audit, OWASP ZAP baseline | Pending decision (DEC-013) |
| Simulator | Python MQTT simulator with the same schema | Proposed design (DEC-005 pending) |

Full analysis is in `05_Architecture_Decision_Records.md` and `04_Technology_Stack.md`.

## 6. Dependencies

### 6.1 Runtime dependencies

| Component | Depends on | Required for | If missing |
|---|---|---|---|
| `C-WEB` | Backend REST/WebSocket; local npm build | Dashboard | No UI; backend still runs |
| `C-API` | `C-SVC`, `C-AUTH`, `C-OBS`, `C-DB` | All API routes | Backend stops |
| `C-MQTT` | `C-BROKER`, `C-SVC` | Telemetry and commands | Offline mode; commands fail clearly |
| `C-SVC` | `C-DOM`, `C-DB`, `C-MQTT`, `C-WS` | Use cases | Affected feature fails |
| `C-AIREST` | `C-AISERV` over localhost HTTP | AI screens (M19–M22) | 503 with clear message; no partial result |
| `C-AISERV` | `C-MODELS`, `C-FILES`, `C-KB` | Inference, fertilizer, advisory | `C-AIREST` reports unavailable |
| `C-FW` | `C-BROKER`, `C-SENSE`, `C-ACT`, rover power | Field operation | Rover stops safely on link loss |
| `C-DB` | `C-SQLITE` only | Persistence | Backend health reports database down |
| `C-DT` | `C-WS`, `C-STATE` events, `C-RC` | Digital Twin view | Panel shows disconnected state |
| `C-MON` | `C-DB`, `C-BROKER`, `C-AISERV` health | `/health` | Health shows degraded state |

### 6.2 Build and development dependencies

| Item | Purpose | State |
|---|---|---|
| Python runtime and pinned Python packages | Backend and AI service | To be defined in Batch 4/6 (`requirements.txt` is empty) |
| Node.js toolchain and pinned npm packages | Next.js build | Approved stack adds a Node toolchain (ADR-001) |
| Mosquitto | Local broker | Approved stack |
| Mermaid renderer | Validate diagram sources | Not selected (Batch 3 diagrams step) |
| Development and test tools | DEC-013 pending | Pending decision |

## 7. Interfaces

| Interface | From → To | Protocol / format | Direction | Auth | Validation owner |
|---|---|---|---|---|---|
| I-REST | `C-WEB` → `C-API` | HTTPS local / HTTP localhost, JSON | Request/response | Bearer token; role check per route | `C-API`, `C-DOM` |
| I-WS | `C-API`/`C-WS` ↔ `C-WEB` | WebSocket `/ws`, JSON events | Bidirectional | Token before subscribe (SEC-333) | `C-WS`, `C-AUTH` |
| I-DB | `C-DB` → `C-SQLITE` | SQLAlchemy ORM over SQLite file | Read/write | Process file access only | `C-DB`; constraints in SQLite |
| I-MQTT | `C-MQTT` ↔ `C-BROKER` ↔ device | MQTT v1 topic tree, JSON payload | Bidirectional | Per-device and backend credentials, ACL | Broker ACL; `C-INGEST` / `C-FW` |
| I-SENSOR | `C-SENSE` → `C-FW` | Electrical signals (ADC, GPIO, UART, I²C, pulse) | Input | Physical only | `C-FW`; ranges per FT-DOC-27 |
| I-ACTUATOR | `C-FW` → `C-ACT` | PWM / digital control | Output | Physical only | `C-FW` interlocks; hardware E-stop |
| I-AI | `C-AIREST` → `C-AISERV` | HTTP localhost:8001, JSON + file | Request/response | `FT_AI_TOKEN` | `C-AIREST` and AI request schemas |
| I-FILES | `C-API`/`C-AIREST`/`C-AISERV` ↔ `C-FILES` | Protected filesystem paths | Read/write | Process file access only | `C-API` upload checks (SEC-335) |
| I-TWIN | `C-WS` → `C-DT` | JSON state events (same stream as dashboard) | Push | Same as I-WS | `C-STATE`, `C-WS` |
| I-LOG | All backend components → `C-LOG`/`C-AUDIT` | Structured log records | Input | Internal | `C-OBS` |
| I-COLAB | Colab → `C-FILES` | Manual model file download | Offline | Manual by developer | `C-MODELS` checksum/version (SEC-337) |

Detailed payloads are fixed in Batch 4 (FT-DOC-24..27).

## 8. Data flow

Summary of the main flows. Full detail is in `07_Data_Flow_Architecture.md` and `08_Communication_Architecture.md`.

| Flow | Path | Data class |
|---|---|---|
| Telemetry | Device/`C-SIM` → `C-BROKER` → `C-MQTT` → `C-INGEST` → `C-DB` + `C-STATE` → `C-WS` → `C-WEB`, `C-DT` | Measured or simulated telemetry |
| Command | `C-WEB` → `C-API` → `C-CMD` → `C-DOM`/`C-SAFE` → `C-BROKER` → `C-FW` → ACK → `C-MQTT` → `C-CMD` → `C-WS` → `C-WEB` | User command, device ACK |
| Auto irrigation | `C-INGEST` → `C-IRR` → `C-SAFE` → `C-CMD` → pump command | Estimated decision from measured/simulated values |
| Safety stop | `C-FW` obstacle/interlock → event → `C-MQTT` → `C-SAFE` → alert + state | Device event; verified physical state |
| AI image | `C-WEB` → `C-API` → `C-AIREST` → `C-AISERV` → result stored → `C-WEB` | User upload; AI result with confidence/abstain |
| Fertilizer | `C-WEB` → `C-API` → `C-AIREST` → `C-FERT` → result stored → `C-WEB` | User structured input; rule-based recommendation |
| Advisory | `C-WEB` → `C-API` → `C-AIREST` → `C-KB` → sourced entry → `C-WEB` | Stored verified advisory |
| Historical telemetry | `C-DB` → `C-API` → `C-WEB`/`C-CH`; export via API | Stored records with source and UTC time |

Data labels used everywhere: `measured telemetry`, `simulated telemetry`, `user command`, `device acknowledgement`, `estimated value` (threshold/rule decision or AI output) and `verified physical state` (device-reported state; E-stop state). The architecture never treats an estimate or a command as a measurement.

## 9. Security considerations

This section follows the FarmTwin Universal Software Security Framework V1.0 (300 baseline controls, SEC-001..SEC-300) plus FarmTwin additions SEC-301..SEC-363. The baseline checklist text is not in the repository (BLK-01). **No control is claimed as implemented or verified.** All statuses are `NOT STARTED` in the security register.

| Area | Architecture rule | Controls (planned) | Status |
|---|---|---|---|
| Trust boundaries | Six boundaries: browser, backend, AI service, broker, device, development/supply chain (FT-DOC-04 threat model, SEC-TM) | — | Proposed design |
| Authentication | Login with username and password; short-lived access token; Argon2id or bcrypt hash (DEC-012 pending) | SEC-301, SEC-302, SEC-306, SEC-307 | Proposed design |
| Authorisation | Backend role check on every protected REST route and WebSocket action; default deny; hide-button is not authorisation | SEC-303, SEC-304, SEC-327 | Proposed design |
| API | Schema validation, error response without internals, CORS restricted to the dashboard origin, size/rate limits | SEC-326, SEC-331, SEC-332, SEC-334 | Proposed design |
| Session | Token expiry, logout ends session, tokens never in URLs/logs | SEC-302, SEC-352 | Proposed design |
| SQL injection | SQLAlchemy parameterised queries only; no string-built SQL | SEC-325 | Proposed design |
| SQLite | File outside web-served folders; foreign keys on; constraints; WAL and busy timeout; encrypted/protected backups where tools allow | SEC-328, SEC-330, SEC-358, SEC-361..363 | Proposed design |
| MQTT | Per-device credentials, anonymous disabled, topic ACL, non-retained command topic, TLS where supported | SEC-308..313, SEC-316 | Proposed design; TLS `To be verified` |
| WebSocket | Token and origin checks before subscription; device permission check; message size and count limits | SEC-333 | Proposed design |
| File upload | Content-type check, extension allowlist, size limit, safe stored name, outside public folder | SEC-335, SEC-341 | Proposed design |
| AI integrity | Registered model versions with checksum; confidence and abstain; no AI path to actuators or chemical prescription | SEC-337..340 | Proposed design |
| Audit and security logging | Login, role changes, device changes, command refusals, settings changes and safety events logged; no secrets in logs | SEC-351, SEC-352, SEC-354 | Proposed design |
| Backup protection | Backup copies protected outside web folders; restore tested before demo | SEC-330, SEC-358 | Proposed design |
| Privacy | GPS tracks and farm location restricted by role and device permission; no tracker or CDN | SEC-346..350 | Proposed design |
| Hardware safety | Physical latching E-stop cuts actuator power; no auto-resume; 3.3V pin rule (HR-01) | SEC-317..324, HR-01..HR-12 | Approved baseline (rule); hardware `To be verified` |
| Secrets | Secrets in an ignored env file or broker password file; scan with Gitleaks | SEC-314, SEC-355 | Proposed design |

## 10. Error and failure handling

| Failure | Detection | Handling | User-visible result |
|---|---|---|---|
| Invalid API input | Schema validation | 422; no state change | Field error text |
| Unauthorised / wrong role | `C-AUTH` | 401 or 403; event logged | Clear message |
| Unknown device | Repository lookup | 404; event logged | Clear message |
| Malformed MQTT message | `C-INGEST` schema check | Reject, log topic and message ID; no retry | None; error count |
| Broker down | `C-MQTT` connect error / health | Backend keeps running; reconnect with backoff; health reports disconnected; commands fail with "broker unavailable" | "MQTT broker unavailable" |
| Wi-Fi loss at device | Broker last will + heartbeat timeout | Device marked offline; commands blocked; alert raised | Offline flag; controls disabled |
| Command lost | No ACK before timeout | Command `failed`; stop command published | Failed state with reason |
| Duplicate telemetry | Same `msg_id` | Deduplicate; store once | None |
| Device ACK for unknown/expired command | `C-CMD` check | Ignore and log | None |
| Device unknown schema version | `C-INGEST` | Reject and log; do not store | None |
| AI service down | `C-AIREST` HTTP error | 503 with clear message; no partial result stored | "AI service unavailable" |
| WebSocket disconnect | Server/client | Client reconnects with backoff (1, 2, 4, 8 s; max 30 s) and re-subscribes | "Reconnecting" state |
| Database error | `C-DB` exception | Roll back transaction; log; return generic 5xx without internals | Generic error; server log detail |
| E-stop active | Firmware sense input / event | Actuator power cut in hardware; backend marks state; unsafe controls disabled; no auto-resume | E-stop banner |
| Backend crash or stop | Process monitor | Firmware interlocks stop actuators on link loss (FR-M17-04) | State shown as offline after restart |

## 11. Limitations

1. The backend is a single process on a laptop. It is not a high-availability design. The backend is a single point of failure for the dashboard, API and AI; it is not in the safety path because of local interlocks.
2. SQLite supports one writer at a time in this architecture (single-writer pattern). It is not assessed for unlimited simultaneous writes or unlimited telemetry volume. Peak load, concurrency and database size must be measured in tests (DBR-05, SEC-362).
3. No precise rover movement, speed or position accuracy is claimed. GPS position depends on the module, sky view and validation (OQ-012). Wheel rotation in the Digital Twin is visual only.
4. AI outputs are advisory. Accuracy, class coverage and abstain thresholds are not measured yet. Models are trained in Colab and copied in manually; there is no training pipeline in the runtime.
5. The hardware design is provisional. Ratings, GPIO, fuses, battery capacity and emergency-stop wiring are `To be verified` or pending decisions (OQ-005..OQ-007, DEC-010). No hardware exists.
6. MQTT TLS on localhost is a recorded exception (SEC-313). TLS on LAN is `To be verified`.
7. No OTA firmware update in scope (EXC-13). Firmware changes are by cable.
8. WebSocket updates depend on the local network; "real-time" is not claimed as a guaranteed latency value. Timing parameters are proposed and `To be verified`.
9. The security baseline of 300 controls is not mapped yet (BLK-01). Security controls in Batch 3 are design intent, not verified evidence.

## 12. Design assumptions

| Ref | Assumption | Effect |
|---|---|---|
| ASM-001 | Single developer, part-time | Simple modular monolith; no microservices |
| ASM-002 | Windows laptop, 8 GB RAM | Local tools; measure memory of Next.js + FastAPI together |
| ASM-003 | No hardware yet | Simulator first; all telemetry is simulated until PH-13 |
| ASM-004 | Simulated telemetry uses the same schema as planned firmware | One MQTT path; schema fixed in Batch 4 |
| ASM-007 | Demo site Wi-Fi; hotspot for hardware tests | Network assumptions in deployment and MQTT |
| ASM-009 | 12V battery and solar must be checked against a power budget | Power architecture provisional |
| ASM-011 | ESP32 pin count is sufficient | GPIO map in Batch 5 |
| ASM-012 | AI models can run on the laptop within 8 GB RAM | Local inference proposed (DEC-009) |
| ASM-015 | No guaranteed internet at demo | Local assets, local AI, cached map tiles |

## 13. Acceptance criteria

| ID | Criterion | Verification |
|---|---|---|
| AC-ARCH-01 | The document names and explains all 15 logical components and their boundaries | Document review |
| AC-ARCH-02 | Every physical command path shows backend auth, validation, safety check and device-side validation | Diagram and text review (ARCH-07, ARCH-08, Batch 7 tests) |
| AC-ARCH-03 | No direct browser-to-SQLite path and no AI-to-actuator path exists in the design | Architecture review; ST-API-06, ST-AI-04 |
| AC-ARCH-04 | All required sections are present in each architecture document | Section checklist |
| AC-ARCH-05 | Technology statements match ADR-001 (SQLite only; Next.js, React, TypeScript, CSS; FastAPI) | Consistency check |
| AC-ARCH-06 | Every open decision is labelled `Pending decision` and matches FT-PM-03; no approval is invented | Register comparison |
| AC-ARCH-07 | Security items cite SEC controls or say `Proposed design`; no control is marked verified without evidence | Security design review |
| AC-ARCH-08 | All claims about hardware, performance and AI are labelled `To be verified` or bounded | Review of limitations and assumptions |

## 14. References

| Reference | Path |
|---|---|
| High-level architecture | `02_System_Architecture/02_High_Level_Architecture.md` |
| Low-level architecture | `02_System_Architecture/03_Low_Level_Architecture.md` |
| Technology stack | `02_System_Architecture/04_Technology_Stack.md` |
| Architecture decision records | `02_System_Architecture/05_Architecture_Decision_Records.md` |
| Component architecture | `02_System_Architecture/06_Component_Architecture.md` |
| Data flow architecture | `02_System_Architecture/07_Data_Flow_Architecture.md` |
| Communication architecture | `02_System_Architecture/08_Communication_Architecture.md` |
| Deployment architecture | `02_System_Architecture/09_Deployment_Architecture.md` |
| Architecture diagrams | `02_System_Architecture/10_Architecture_Diagrams.md` |
| Source architecture documents | `docs/03_System_Architecture/FT-DOC-09..12, 15..20` |
| Technology decision | `docs/03_System_Architecture/ADR-001-Technology-Stack.md` |
| Requirements | `docs/02_Requirements/FT-DOC-07_Requirements_Specification.md` |
| Decision register | `docs/00_Project_Management/FT-PM-03_Decision_Register.md` |
| Assumptions register | `docs/00_Project_Management/FT-PM-04_Assumptions_Register.md` |
| Security architecture | `docs/15_Security_and_Privacy/05_SECURITY_ARCHITECTURE.md` |
| Threat model | `docs/15_Security_and_Privacy/04_THREAT_MODEL.md` |
| Batch 3 review report | `docs/00_Project_Management/12_Batch_3_Review_Report.md` |

## 15. Status

`Draft – for review`. No part is `Implemented` or `Tested`. Batch 3 is not approved until the project owner approves it.
