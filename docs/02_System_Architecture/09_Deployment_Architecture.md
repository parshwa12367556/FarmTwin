# Deployment Architecture

| Field | Value |
|---|---|
| Document ID | PLAN-ARCH-09 |
| Title | Deployment Architecture |
| Version | 0.3.0 |
| Status | Draft – for review |
| Date | 2026-12-22 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-20 (DEC-014) |
| 0.3.0 | 2026-12-22 | Developer | Expanded to full Batch 3 document: local and production views, processes, ports, start order, configuration, backup, failure handling, limitations, assumptions, acceptance criteria |

## 1. Purpose

This document describes where each FarmTwin part runs, in which environments, with which ports, in which start order and with which failure behaviour. It separates the local 8 GB development setup from a proposed production view.

Hardware is not purchased. Installation steps are in Batch 8 (FT-DOC-66). All parts are `Proposed design` unless marked `Approved baseline`. No port is exposed to the public internet.

## 2. Scope

In scope: environments, process list and ports, start and stop order, configuration variable names, backup and restore rules, security notes, update and rollback, failure handling, assumptions and acceptance criteria for deployment.

Out of scope: installation commands, hardware assembly, cloud provider selection, detailed TLS certificate setup, CI/CD (not in current scope).

## 3. Design overview

### 3.1 Environments

| ID | Environment | Where | Purpose | Status |
|---|---|---|---|---|
| ENV-01 | Development | Windows laptop, 8 GB RAM | Build and test the full flow with the simulator | Proposed design |
| ENV-02 | Training | Google Colab | Dataset checks and model training (offline step) | Approved baseline |
| ENV-03 | Demo (offline) | Laptop, no internet; simulator or rover over local Wi-Fi/hotspot | Final demonstration | Proposed design |
| ENV-04 | Hardware test | Laptop + rover + Wi-Fi/hotspot | PH-13 and PH-14 hardware testing | Proposed design |
| ENV-05 | Cloud (optional) | Remote host | Only if local needs exceed the laptop | Pending decision (DEC-003, DEC-009) |

ADR-001 applies to every environment: SQLite only (`FarmTwin.db`). Large files (AI images, model artifacts) may live in protected folders; their metadata and references stay in SQLite.

### 3.2 Local development view (ENV-01)

All processes run on one Windows laptop. Figure FT-DOC-20-1 (`docs/diagrams/FT-DOC-20_Fig-1.mmd`) shows this deployment.

| Process | Technology | Port | Bind | Purpose |
|---|---|---|---|---|
| `mosquitto` | Eclipse Mosquitto | 1883 | localhost now; LAN with authentication for hardware tests | MQTT broker |
| `farmtwin-api` | Python, FastAPI, Paho-MQTT thread, WebSocket `/ws` | 8000 | localhost or LAN for a phone on the same network | REST API, WebSocket, MQTT client, SQLite owner |
| `farmtwin-ai` | Python, FastAPI | 8001 | localhost only | Inference, fertilizer rules, advisory |
| Next.js frontend | Next.js, React, TypeScript | 3000 proposed, or 8000 as static export | localhost | Dashboard; serving method is DEC-008 pending |
| `sim_device.py` | Python, Paho-MQTT | — | outbound only | Simulated device (C-SIM) |
| Browser | Chrome or Edge with WebGL | — | — | Dashboard, Twin, map, charts |
| ESP32 firmware (ENV-04) | ESP32 DevKit V1 | — | outbound only | Field device |

No port is open to the internet. Any LAN exposure during hardware tests needs authentication on the broker and the API.

### 3.3 Production view (proposed, not approved)

Production is documented separately from the local development setup. It is a target view only; no production deployment is approved or planned now (DEC-010, owner rule SEC-360).

| Aspect | Local development (ENV-01/03/04) | Proposed production view |
|---|---|---|
| Hosting | One Windows laptop | Host approved by the owner; no cloud choice yet |
| Database | SQLite file `FarmTwin.db` on the laptop | SQLite file `FarmTwin.db` on a protected disk with restricted permissions; backup routine |
| Broker | Local Mosquitto on localhost; LAN with auth for hardware tests | Mosquitto on the host, authenticated clients, TLS where supported; no public exposure |
| Backend | `farmtwin-api` on port 8000, localhost or LAN | `farmtwin-api` behind local access control; TLS termination method `To be verified`; same SQLite-only rule |
| AI service | `farmtwin-ai` on localhost:8001 | Local AI service on localhost or restricted host network; no public endpoint |
| Frontend | Next.js server on 3000 or static export via FastAPI on 8000 (DEC-008) | Same serving choice as DEC-008 |
| Transport security | HTTP on localhost (recorded limited exception) | TLS required on any non-localhost link; certificate setup `To be verified` |
| Access | Local developer account | Least-privilege service account for the backend; file permissions on SQLite, backups and files |
| Monitoring | Health endpoint `/health` | Health endpoint plus host logs; no external monitoring service in scope |
| Deployment gate | No gate | Owner authorisation and acceptance review required before any deployment (SEC-360) |

New infrastructure (reverse proxy, container, database server) is not introduced. If a production host needs it, it must be documented and approved first.

## 4. Component responsibilities

| Item | Responsibility |
|---|---|
| `farmtwin-api` process | API, WebSocket, MQTT client, services, SQLite migrations on start |
| `farmtwin-ai` process | Load model and KB files; serve inference, fertilizer and advisory |
| Mosquitto process | Authenticate and route MQTT; enforce ACL |
| Frontend process or static export | Serve Next.js dashboard build; static assets local |
| `C-SIM` process | Publish simulated telemetry and ACK on the same MQTT path |
| `C-FW` rover | Field device; safe on link loss; no dependency on laptop for safety |
| `C-SQLITE` file | Single application database; not web-served; protected |
| `C-FILES` folder | Protected images, model files and KB files |
| `.env` files | Secrets and configuration; ignored by git |

## 5. Technical decisions

| Decision | Choice | Status |
|---|---|---|
| Database per environment | SQLite only in ENV-01 to ENV-05 | Approved baseline (ADR-001, DBR-01) |
| Broker host | Local Mosquitto first | Pending decision (DEC-003) |
| Frontend serving | Next.js server on 3000 or static export served by FastAPI on 8000 | Pending decision (DEC-008) |
| AI inference location | Local service on localhost:8001 | Pending decision (DEC-009) |
| WebSocket transport | FastAPI native WebSocket `/ws` | Pending decision (DEC-006) |
| Runtime on 8 GB laptop | Next.js + FastAPI + AI service + Mosquitto together | To be verified (memory measurement in PH-02/PH-03) |
| Offline demo | Local assets; cached map tiles; local AI | Proposed design (NFR-REL-06, ASM-015) |
| Firmware update | USB re-flash; no OTA | Approved baseline (EXC-13) |
| Production deployment | Requires explicit owner authorisation | Approved baseline (SEC-360) |

## 6. Dependencies

| Process or item | Depends on |
|---|---|
| Mosquitto | Config file, password file, ACL file, port 1883 |
| `farmtwin-api` | Broker, SQLite file and folder permissions, `.env` with `FT_DB_URL`, `FT_SECRET_KEY`, `FT_MQTT_*`, AI URL/token |
| `farmtwin-ai` | Model folder (`FT_MODEL_DIR`), KB folder (`FT_KB_DIR`), Python packages, `FT_AI_TOKEN` |
| Frontend | Backend REST/WebSocket, `NEXT_PUBLIC_API_BASE`, `NEXT_PUBLIC_WS_URL`; Node toolchain at build; DEC-008 choice |
| Simulator | Broker credentials for its own device ID |
| Rover | Power, Wi-Fi/hotspot, broker reachability, per-device credential, firmware |
| Backups | Writable protected backup folder; SQLite copy; restore procedure |
| Colab training | Dataset copy (manual); manual model file download to `C-FILES` |

## 7. Interfaces

| Deployment interface | Where | Purpose |
|---|---|---|
| HTTP REST `:8000` | `farmtwin-api` | Browser API, health check |
| WebSocket `:8000/ws` | `farmtwin-api` | Live updates |
| HTTP `:8001` | `farmtwin-ai` | Backend AI calls only; localhost |
| MQTT `:1883` | Mosquitto | Device, simulator and backend MQTT |
| Frontend HTTP `:3000` or `:8000` | Next.js server or FastAPI static export | Dashboard pages |
| Filesystem paths | `C-SQLITE`, `C-FILES`, `.env`, backups | Protected local files |
| `GET /health` | `farmtwin-api` | Database, broker and AI availability (`FR-M18-03`) |

## 8. Data flow

Deployment placement of data paths:

| Data | Path in ENV-01 |
|---|---|
| Browser to backend | Browser → frontend origin → `farmtwin-api` port 8000 (REST, WebSocket); per DEC-008 |
| Backend to database | `farmtwin-api` → `FarmTwin.db` file (same host) |
| Backend to broker | `farmtwin-api` → localhost:1883 |
| Broker to device | Mosquitto → rover or simulator over local network or localhost |
| Backend to AI | `farmtwin-api` → localhost:8001 |
| Digital Twin data | `farmtwin-api` → WebSocket → browser `C-DT` |
| Model export | Colab → manual download → protected model folder → `farmtwin-ai` |
| Backup | `FarmTwin.db` copy → protected backup folder; restore tested |

## 9. Security considerations

| Area | Rule | Controls |
|---|---|---|
| Network exposure | No port open to the internet; AI service and development broker bind to localhost; LAN with authentication for hardware tests | SEC-308, SEC-313, NFR-SEC-06 |
| Transport | TLS on any non-localhost deployment link; localhost development is a recorded limited exception | SEC-313 (`To be verified`) |
| Broker | Anonymous disabled; per-device credentials; ACL; protected password file | SEC-308..310, SEC-316 |
| Secrets | `.env` ignored by git; secrets not in docs, README or logs; `FT_AI_TOKEN` only on localhost | SEC-314, SEC-355, SEC-352 |
| Database | SQLite file and backups outside web-served folders; restricted permissions; backup before migration and demo; restore tested | SEC-330, SEC-358, DBR-07, DBR-10 |
| Files | Uploaded images and model files in protected folder; metadata in SQLite; model checksum and version | SEC-335, SEC-337, SEC-341 |
| Backend access | LAN access needs authentication, strong tokens and CORS restricted to the dashboard origin | SEC-302, SEC-332 |
| Firmware update | USB re-flash only; actuators isolated while flashing | SEC-324, EXC-13 |
| Release | No production deployment without owner authorisation and acceptance review | SEC-360 |

## 10. Error and failure handling

| Failure | Detection | Handling |
|---|---|---|
| Broker not running | Backend connect error | Health shows down; reconnect with backoff; commands fail clearly |
| AI service not running | `C-AIREST` HTTP error | 503 with clear message; other modules continue |
| Database locked or missing | `C-DB` error / health check | Backend health reports database down; no silent fallback database |
| Frontend build or serve failure | Start check | Dashboard unavailable; backend and rover safety unaffected |
| Backend stop or crash | Process exit | Rover interlocks stop actuators on link loss; web clients reconnect; SQLite transactions roll back |
| AI service stop | Health check | AI routes return 503; simulator and rest of the system continue |
| Wi-Fi loss at rover | Broker last will + heartbeat timeout | Device offline; commands blocked; device stops on deadman timeout; alert raised |
| Port already in use | Start error | Process fails clearly; document start order and free the port; no automatic port change |
| Migration failure | Migration error | Stop startup; restore backup taken before migration; do not leave partial schema |
| Disk full or file error | OS error | Write rejected; transaction rollback; log detail; backup not overwritten |
| Demo with no internet | Offline checklist | Local assets, local AI, cached map tiles, pre-loaded history if telemetry fails |
| Unexpected restart | Start order | Start Mosquitto, backend, AI, frontend, browser, simulator/rover; check `/health` |

## 11. Limitations

1. The development laptop is a single point of failure for the dashboard, API and AI; it is not in the safety path because of local firmware and hardware interlocks.
2. Local process memory use (Next.js + FastAPI + AI + Mosquitto) on 8 GB RAM is not measured yet (`To be verified`).
3. Port 3000 vs 8000 depends on DEC-008; the deployment is not final until that decision is approved.
4. The production view is a target description, not an approved deployment. No cloud host is chosen. DEC-003 and DEC-009 stay pending.
5. TLS setup, certificate handling and secure boot support are `To be verified`.
6. No containerisation, CI/CD or OTA update exists or is planned without approval.
7. Colab training has no runtime dependency, so model updates need manual download and registry.
8. Timing, time-zone and clock behaviour across machines depend on UTC storage; device clock skew is handled by server receive time.

## 12. Design assumptions

| Ref | Assumption |
|---|---|
| ASM-002 | Windows laptop, 8 GB RAM |
| ASM-003 | No hardware yet; simulator first |
| ASM-007 | Demo site Wi-Fi; hotspot for hardware tests |
| ASM-015 | No guaranteed internet at demo |
| — | One backend process owns `FarmTwin.db` during a run |
| — | Local Mosquitto is sufficient for one rover and one simulator device |
| — | The browser is Chrome or Edge with WebGL (NFR-COMP-02) |
| — | Ports 1883, 8000 and 8001 are available on the laptop; 3000 if option (a) of DEC-008 is approved |

## 13. Acceptance criteria

| ID | Criterion | Verification |
|---|---|---|
| AC-DEP-01 | Every process, port and bind address is listed and matches FT-DOC-20 baseline | Consistency check |
| AC-DEP-02 | Local development and production views are separate; no production deployment claimed | Document review |
| AC-DEP-03 | SQLite is the only database in every environment | Review against ADR-001 |
| AC-DEP-04 | Start and stop order is defined; rover safe on backend stop | Review and PH tests |
| AC-DEP-05 | Configuration variable names are listed; no secret values are present | Review |
| AC-DEP-06 | Backup, restore and migration failure handling are defined | Review |
| AC-DEP-07 | Security rules match SEC-ARCH and no port is claimed public | Security review |
| AC-DEP-08 | Pending choices (DEC-003, DEC-008, DEC-009) are marked `Pending decision` | Register comparison |

## 14. References

| Reference | Path |
|---|---|
| System architecture overview | `02_System_Architecture/01_System_Architecture_Overview.md` |
| High-level architecture | `02_System_Architecture/02_High_Level_Architecture.md` |
| Low-level architecture | `02_System_Architecture/03_Low_Level_Architecture.md` |
| Communication architecture | `02_System_Architecture/08_Communication_Architecture.md` |
| Source deployment architecture | `docs/03_System_Architecture/FT-DOC-20_Deployment_Architecture.md` |
| Source IoT communication | `docs/03_System_Architecture/FT-DOC-12_IoT_Communication_Architecture.md` |
| Technology decision | `docs/03_System_Architecture/ADR-001-Technology-Stack.md` |
| Security architecture | `docs/15_Security_and_Privacy/05_SECURITY_ARCHITECTURE.md` |
| Backup and recovery security | `docs/15_Security_and_Privacy/19_BACKUP_AND_RECOVERY_SECURITY.md` |
| Secrets and dependency management | `docs/15_Security_and_Privacy/10_SECRETS_AND_DEPENDENCY_MANAGEMENT.md` |
| Decision register | `docs/00_Project_Management/FT-PM-03_Decision_Register.md` |

## 15. Status

`Draft – for review`. No part is `Implemented` or `Tested`. No production deployment is approved.
