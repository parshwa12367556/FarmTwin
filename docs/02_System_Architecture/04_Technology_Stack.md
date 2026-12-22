# Technology Stack

| Field | Value |
|---|---|
| Document ID | PLAN-ARCH-04 |
| Title | Technology Stack |
| Version | 0.3.0 |
| Status | Draft – for review |
| Date | 2026-12-22 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from ADR-001 (DEC-014) |
| 0.3.0 | 2026-12-22 | Developer | Expanded to full Batch 3 document: technology mapping, dependencies, interfaces, security, limitations, assumptions, acceptance criteria |

## 1. Purpose

This document lists the approved technology stack for FarmTwin and the rules that keep all modules on one stack. It does not introduce new technology. All choices follow ADR-001 unless a decision changes it.

No code exists. Version numbers are `To be verified` at implementation and are pinned at that time. Nothing is `Implemented` or `Tested`.

## 2. Scope

In scope: approved frontend, backend, database, IoT, Digital Twin, charts, GPS mapping, hardware firmware and AI/ML technology; database rules; excluded technology; dependency rules; security and compatibility considerations.

Out of scope: installation steps (Batch 8), Python/Node package versions, database schema (Batch 4), hardware component ratings (Batch 5), AI model architecture detail (Batch 6).

## 3. Design overview

### 3.1 Approved stack

| Layer | Technology | Component(s) | Status |
|---|---|---|---|
| Frontend framework | Next.js | `C-WEB` | Approved baseline (ADR-001) |
| UI library | React.js | `C-RC` | Approved baseline (ADR-001) |
| Frontend language | TypeScript | `C-WEB`, `C-RC` | Approved baseline (ADR-001) |
| Styling | CSS | `C-WEB`, `C-RC` | Approved baseline (ADR-001) |
| Backend language | Python | `C-API`, `C-SVC`, `C-DOM`, `C-AISERV` | Approved baseline (ADR-001) |
| Backend framework | FastAPI | `C-API`, `C-AISERV` | Approved baseline (ADR-001) |
| Database | SQLite only, single file `FarmTwin.db` | `C-SQLITE` | Approved baseline (ADR-001) |
| ORM | SQLAlchemy | `C-DB` | Approved baseline (ADR-001) |
| Migrations | SQLite migration process | `C-DB` | Approved baseline (DBR-06) |
| IoT communication | MQTT + Eclipse Mosquitto | `C-BROKER` | Approved baseline (ADR-001) |
| MQTT client | Paho-MQTT | `C-MQTT`, `C-FW` | Approved baseline (ADR-001) |
| Real-time UI | WebSocket (FastAPI native, proposed) | `C-WS` | Pending decision (DEC-006) |
| Digital Twin | Three.js | `C-DT` | Approved baseline (ADR-001) |
| Charts | Chart.js | `C-CH` | Approved baseline (ADR-001) |
| GPS mapping | Leaflet | `C-MAP` | Approved baseline (ADR-001) |
| Hardware firmware | ESP32 DevKit V1, Arduino framework | `C-FW` | Approved baseline (ADR-001) |
| AI/ML training | Python, Google Colab | `C-COLAB` | Approved baseline (ADR-001) |
| Candidate AI models | Models per the approved AI requirements (e.g. MobileNetV3-class CNN, YOLOv8n, Random Forest/XGBoost) | `C-AISERV`, `C-MODELS` | Approved baseline requirements; training framework DEC-002 pending |

### 3.2 Technology by component

| Component | Technology | Notes |
|---|---|---|
| `C-WEB`, `C-RC`, `C-DT`, `C-MAP`, `C-CH` | Next.js, React, TypeScript, CSS, Three.js, Leaflet, Chart.js | All packages bundled locally; no CDN; no external font |
| `C-API`, `C-SVC`, `C-DOM`, `C-AUTH`, `C-OBS` | Python, FastAPI, Pydantic | Pydantic schemas for request and MQTT payload validation |
| `C-DB` | SQLAlchemy ORM over SQLite | Parameterised queries only; foreign keys on; WAL and busy timeout where suitable |
| `C-SQLITE` | SQLite file `FarmTwin.db` | Only application database |
| `C-MQTT` | Paho-MQTT in a background thread | Reconnect with backoff; timeouts |
| `C-BROKER` | Eclipse Mosquitto | Per-device credentials, ACL, non-retained command topic |
| `C-FW` | ESP32 DevKit V1, Arduino framework | Provisional hardware; ratings `To be verified` |
| `C-SIM` | Python MQTT simulator | Same schema as firmware; `source: simulated` only (DEC-005 pending) |
| `C-AISERV`, `C-FERT`, `C-KB`, `C-MODELS` | Python, FastAPI, model runtime per DEC-002 | Local inference service on localhost:8001 (DEC-009 pending) |
| `C-FILES` | Protected local filesystem | Images, model artifacts and KB files; metadata in SQLite |
| `C-COLAB` | Google Colab notebooks | Offline training; manual model export |
| Development/test tools | Gitleaks, Bandit, pip-audit, npm audit, OWASP ZAP baseline (proposed) | Pending decision (DEC-013) |
| Diagram validation | Mermaid renderer (proposed) | Tool not selected yet |

## 4. Component responsibilities

| Item | Responsibility |
|---|---|
| Approved stack table | Single list of allowed technologies for all 22 modules |
| Database rules DBR-01..DBR-10 | Binding rules for SQLite and SQLAlchemy use |
| Excluded technology list | Technology that must not be added without owner approval |
| Dependency rules | Pinning, local assets, offline demo, no hidden foreign dependency |

## 5. Technical decisions

| ID | Choice | Status |
|---|---|---|
| ADR-001 | Final stack; SQLite only; DBR-01..DBR-10; closes DEC-004 | Approved (2026-12-21) |
| DEC-002 | Training framework: PyTorch recommended (TensorFlow/Keras alternative) | Pending decision |
| DEC-003 | MQTT broker host: local Mosquitto recommended | Pending decision |
| DEC-005 | Simulator approach: MQTT simulator with same schema recommended | Pending decision |
| DEC-006 | WebSocket transport: FastAPI native WebSocket recommended | Pending decision |
| DEC-007 | User authentication: multi-user roles with access and refresh tokens recommended | Pending decision |
| DEC-008 | Frontend delivery: static export served by FastAPI recommended; Next.js server alternative | Pending decision |
| DEC-009 | AI inference location: local service recommended | Pending decision |
| DEC-012 | Password hash: Argon2id recommended; bcrypt alternative | Pending decision |
| DEC-013 | Security tools and scan timing | Pending decision |
| DEC-014 | Numbered documentation tree is the working structure | Approved (2026-12-21) |
| DBR-01 | SQLite is the only database | Approved baseline (ADR-001) |
| DBR-02 | Use SQLAlchemy for database operations | Approved baseline |
| DBR-03 | Use foreign keys, indexes, constraints and transactions | Approved baseline |
| DBR-04 | Enable SQLite foreign-key enforcement (`PRAGMA foreign_keys=ON`) | Approved baseline |
| DBR-05 | WAL mode and busy timeout where suitable | Approved baseline |
| DBR-06 | Controlled migration process | Approved baseline |
| DBR-07 | Protect database files and backups | Approved baseline |
| DBR-08 | Retention and archival policy for telemetry | Approved baseline |
| DBR-09 | Never store passwords in plain text | Approved baseline |
| DBR-10 | Test backup restore and database integrity | Approved baseline |

## 6. Dependencies

### 6.1 Runtime dependencies

| Component | Dependency | Notes |
|---|---|---|
| Backend | Python runtime, FastAPI, Pydantic, SQLAlchemy, Paho-MQTT | Versions pinned in `requirements.txt` (currently empty; Batch 4) |
| Database | SQLite engine (bundled with Python), migration tool | No server process |
| Broker | Eclipse Mosquitto | Local service and config file |
| Frontend | Node.js toolchain (build time), Next.js, React, TypeScript, Three.js, Chart.js, Leaflet | Local npm packages; no CDN |
| AI service | Python runtime, model runtime per DEC-002, model files | Copied from Colab manually |
| Firmware | Arduino framework toolchain for ESP32 | Installed in PH-13 (Batch 5) |
| Simulator | Python and Paho-MQTT | Runs on the laptop |
| Diagrams | Mermaid renderer (proposed) | Documentation-only tool |

### 6.2 Dependency rules

1. Pin Python dependencies; run Bandit and pip-audit before each phase exit (`SEC-356`).
2. Pin Node dependencies; run `npm audit` before each phase exit (`SEC-356`, DEC-013 pending).
3. No runtime internet call. All frontend packages, fonts and icons are local; map tiles are cached for the demo area (`NFR-REL-06`, `SEC-350`).
4. No technology is added without documenting necessity and owner approval (project brief, Section 3).
5. MQTT is a communication protocol, not a database.

## 7. Interfaces

| Technology | Interface it provides | Consumed by |
|---|---|---|
| FastAPI | REST HTTP endpoints, `/health`, WebSocket `/ws` | Next.js app, tests |
| Pydantic | Request/response and payload validation | FastAPI routes, MQTT ingest |
| SQLAlchemy | ORM sessions and repositories over SQLite | `C-SVC`, `C-DB` |
| Paho-MQTT | Publish/subscribe to Mosquitto | `C-MQTT`, `C-FW`, `C-SIM` |
| Mosquitto | MQTT broker on port 1883 (localhost; LAN with auth) | `C-MQTT`, `C-FW`, `C-SIM` |
| Next.js/React | Browser UI, client API/WebSocket calls | Browser users |
| Three.js / Leaflet / Chart.js | 3D view, map view, chart components | Next.js pages |
| AI service (FastAPI) | Localhost HTTP API on port 8001 | `C-AIREST` only |
| Protected file storage | File paths for images, models, KB | `C-API`, `C-AIREST`, `C-AISERV` |
| ESP32 firmware | MQTT, sensor inputs, actuator outputs | Rover hardware |

## 8. Data flow

The stack implements these data paths (detail in `07_Data_Flow_Architecture.md`):

| Path | Technologies |
|---|---|
| Browser to backend | Next.js client → FastAPI REST; WebSocket `/ws` |
| Backend to database | FastAPI service → SQLAlchemy → SQLite `FarmTwin.db` |
| Backend to broker | Paho-MQTT → Mosquitto |
| Broker to device | Mosquitto → Paho-MQTT on ESP32 (or simulator) |
| Device to sensors/actuators | ESP32 GPIO/ADC/UART/I2C/pulse ←→ hardware |
| Backend to AI | HTTP localhost:8001 with `FT_AI_TOKEN` |
| Backend to Digital Twin | WebSocket state events → Three.js |
| Historical telemetry | SQLite → API → Chart.js / report export |
| Training to model | Colab → manual download → protected model folder → AI service |

## 9. Security considerations

| Area | Rule | Controls |
|---|---|---|
| Database | SQLite only; SQLAlchemy parameterised queries; foreign keys on; constraints; protected file and backups; no plain-text passwords | DBR-01..DBR-10, SEC-325, SEC-328, SEC-330, SEC-361..363 |
| Frontend | No secret in frontend code; output escaping; no external tracker, font or CDN; local assets | SEC-314, SEC-336, SEC-350 |
| Backend | Input validation, role check, safe error responses, CORS restriction, rate limits | SEC-303, SEC-326, SEC-331, SEC-332, SEC-334 |
| MQTT | Per-device credentials, ACL, no anonymous access, non-retained commands, TLS where supported | SEC-308..313, SEC-316 |
| Dependencies | Pinned versions; secret scans, static analysis and dependency audits per phase exit | SEC-355..357, DEC-013 pending |
| Secrets | Ignored env file, broker password file; never in repo, docs, logs or frontend | SEC-314, SEC-355, SEC-352 |
| AI | Registered model files with checksum; confidence and abstain | SEC-337..340 |
| Hardware | ESP32 3.3V pin rule; E-stop in actuator power path | HR-01, HR-02, SEC-317..324 |

No control is marked `Implemented` or `Verified`. Baseline SEC-001..SEC-300 mapping is pending (BLK-01).

## 10. Error and failure handling

| Failure | Handling |
|---|---|
| SQLite error | Roll back transaction; log detail; return generic error to the browser |
| MQTT broker down | Backend keeps running; reconnect with backoff; health degraded; commands fail clearly |
| AI service down | 503 to caller; no partial result stored |
| Frontend build failure | Dashboard unavailable; backend and rover safety unaffected |
| Dependency vulnerability | Recorded in vulnerability register; fix and retest before phase exit (SEC-359) |
| Missing secret | Backend refuses to start or fails health check; no default fallback secret is used |
| Model file missing or checksum mismatch | AI service refuses to load the model; returns clear error |
| Disk or file permission error | File write fails; transaction rolls back; log detail |

## 11. Limitations

1. The stack is fixed for local, single-developer use on 8 GB RAM. Cloud services are not part of the release (ENV-05 optional, pending decisions DEC-003 and DEC-009).
2. SQLite is the only database. It is not assumed to support unlimited writes or telemetry volume; concurrency and volume must be tested.
3. Exact library versions and compatibility matrix are not fixed yet. They are `To be verified` during PH-02 and PH-03.
4. Next.js and FastAPI must fit in memory together. This has not been measured (ADR-001, `To be verified`).
5. AI model runtime is not selected until DEC-002 is resolved.
6. TLS for MQTT on LAN and secure boot support on the ESP32 are `To be verified` (SEC-313, SEC-323).
7. The Node toolchain adds a second runtime to the laptop. This is accepted in ADR-001; memory use must be measured.
8. No OTA firmware update in scope (EXC-13).

## 12. Design assumptions

| Ref | Assumption |
|---|---|
| ASM-002 | Windows laptop, 8 GB RAM |
| ASM-004 | Simulator uses the same schema as planned firmware |
| ASM-008 | Public datasets with suitable licences can be found (To be verified) |
| ASM-012 | Local AI inference fits in 8 GB RAM (To be verified) |
| ASM-015 | No guaranteed internet at the demo |
| — | SQLite file size and write rate for the demo stay within single-driver limits (To be verified) |
| — | Local Mosquitto is sufficient for one rover and one simulator device |

## 13. Acceptance criteria

| ID | Criterion | Verification |
|---|---|---|
| AC-TECH-01 | Every technology in Section 3.1 matches ADR-001 and the approved stack | Consistency check |
| AC-TECH-02 | No excluded database or frontend baseline appears in active design text | Keyword search |
| AC-TECH-03 | Every pending technology choice is marked `Pending decision` and matches FT-PM-03 | Register comparison |
| AC-TECH-04 | Dependency rules (pinning, local assets, offline demo) are stated | Document review |
| AC-TECH-05 | Security section cites controls and does not claim verification | Security review |
| AC-TECH-06 | Version numbers are not invented; unpinned versions are marked `To be verified` | Review |

## 14. References

| Reference | Path |
|---|---|
| Architecture decision record | `docs/03_System_Architecture/ADR-001-Technology-Stack.md` |
| Architecture decision records (Batch 3) | `02_System_Architecture/05_Architecture_Decision_Records.md` |
| System architecture overview | `02_System_Architecture/01_System_Architecture_Overview.md` |
| Component architecture | `02_System_Architecture/06_Component_Architecture.md` |
| Deployment architecture | `02_System_Architecture/09_Deployment_Architecture.md` |
| Decision register | `docs/00_Project_Management/FT-PM-03_Decision_Register.md` |
| Requirements | `docs/02_Requirements/FT-DOC-07_Requirements_Specification.md` |
| Security architecture | `docs/15_Security_and_Privacy/05_SECURITY_ARCHITECTURE.md` |
| Secrets and dependency management | `docs/15_Security_and_Privacy/10_SECRETS_AND_DEPENDENCY_MANAGEMENT.md` |

## 15. Status

`Draft – for review`. No part is `Implemented` or `Tested`.
