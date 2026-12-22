# High Level Architecture

| Field | Value |
|---|---|
| Document ID | PLAN-ARCH-02 |
| Title | High Level Architecture |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-22 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created from the 02_System_Architecture structure request |
| 0.2.0 | 2026-12-22 | Developer | Replaced skeleton with full Batch 3 document |

## 1. Purpose

This document shows the high-level architecture of FarmTwin: the zones, the 15 logical components, how they connect and where the trust boundaries are. It bridges the system overview (`01_System_Architecture_Overview.md`) and the low-level design (`03_Low_Level_Architecture.md`).

All parts are `Proposed design` unless marked `Approved baseline`. No code exists. Hardware is not purchased.

## 2. Scope

In scope: logical zones, components, data and control paths between zones, trust boundaries, deployment placement at high level, and the separation rules between presentation, business logic, persistence, device communication, hardware execution, AI and Digital Twin.

Out of scope: internal class design (ARCH-03), payload schemas (Batch 4), hardware circuits (Batch 5), Digital Twin scene design and AI model detail (Batch 6).

## 3. Design overview

### 3.1 Zones

| Zone | Components | Trust level | Runs on |
|---|---|---|---|
| Presentation | `C-WEB`, `C-RC`, `C-DT`, `C-MAP`, `C-CH` | Untrusted input (TB-01) | Browser / Next.js app |
| Backend | `C-API`, `C-AUTH`, `C-SVC`, `C-DOM`, `C-DB`, `C-MQTT`, `C-WS`, `C-OBS` | Trusted local code (TB-02) | `farmtwin-api` process, port 8000 |
| AI | `C-AISERV`, `C-FERT`, `C-KB`, `C-MODELS`; bridge `C-AIREST` in backend | Local service (TB-03) | `farmtwin-ai` process, localhost:8001 |
| Communication broker | `C-BROKER` | Boundary zone (TB-04) | Local Mosquitto, port 1883 |
| Device / edge | `C-FW`, `C-SENSE`, `C-ACT` | Physical world (TB-05) | ESP32 DevKit V1 rover, provisional |
| Development / supply chain | `C-SIM`, `C-COLAB`, repo, packages | Supply chain (TB-06) | Development laptop, Google Colab (offline) |

### 3.2 High-level diagram

```mermaid
flowchart TB
    subgraph PRES["Presentation zone (browser)"]
        WEB["C-WEB Next.js shell"]
        RC["C-RC React components"]
        DT["C-DT Three.js Digital Twin"]
        MAP["C-MAP Leaflet map"]
        CH["C-CH Chart.js charts"]
    end
    subgraph EDGE["Edge zone (rover, provisional hardware)"]
        FW["C-FW ESP32 firmware"]
        SENSE["C-SENSE sensors"]
        ACT["C-ACT actuators + E-stop"]
    end
    subgraph COMM["Communication zone (local)"]
        BROKER["C-BROKER Mosquitto"]
        MQTT["C-MQTT Paho client (backend)"]
        WS["C-WS WebSocket (backend)"]
    end
    subgraph BACK["Backend zone: farmtwin-api (FastAPI)"]
        API["C-API REST routers M01-M22"]
        AUTH["C-AUTH"]
        SVC["C-SVC application services"]
        DOM["C-DOM domain rules"]
        DAL["C-DB SQLAlchemy data access"]
        DB[("C-SQLITE FarmTwin.db")]
        FILES[("C-FILES protected files")]
        OBS["C-OBS logging, audit, monitoring"]
    end
    subgraph AIZ["AI zone: farmtwin-ai (localhost:8001)"]
        AIREST["C-AIREST AI bridge (in backend)"]
        AIS["C-AISERV, C-FERT, C-KB, C-MODELS"]
    end
    SIM["C-SIM simulator (same MQTT schema)"]
    COLAB["C-COLAB training (offline step)"]
    WEB --> RC
    RC --> DT
    RC --> MAP
    RC --> CH
    WEB -->|"REST"| API
    API --> AUTH
    API --> SVC
    SVC --> DOM
    SVC --> DAL
    DAL --> DB
    SVC --> FILES
    SVC --> MQTT
    SVC --> WS
    WS -->|"WebSocket"| WEB
    API --> AIREST
    AIREST -->|"HTTP localhost"| AIS
    MQTT -->|"MQTT"| BROKER
    BROKER -->|"MQTT"| FW
    BROKER -->|"MQTT"| SIM
    FW --> SENSE
    FW --> ACT
    API --> OBS
    COLAB -. "manual model export" .-> AIS
```

Figure PLAN-ARCH-02-1: High-level zone and component architecture. Source: `docs/diagrams/PLAN-ARCH-02_Fig-1.mmd`.

For the system context with users see `docs/diagrams/FT-DOC-09_Fig-1.mmd` (Figure FT-DOC-09-1).

### 3.3 Trust boundaries

| Boundary | Between | Data crossing | Control |
|---|---|---|---|
| TB-01 | User device ↔ backend | Credentials, commands, uploads, settings | TLS in production; token auth; role checks; validation; CORS; rate limits |
| TB-02 | Backend internal | Services, SQLite file | Layered access; parameterised queries; transactions; constraints |
| TB-03 | Backend ↔ AI service | Images, structured input, predictions | Localhost only; `FT_AI_TOKEN`; validation; registered model versions |
| TB-04 | Broker ↔ backend and devices | Telemetry, commands, ACK, events | Per-device credentials; ACL; topic separation |
| TB-05 | Device ↔ physical world | Sensor signals, actuator power | Physical E-stop; firmware interlocks; 3.3V rule; fuses |
| TB-06 | Development / supply chain | Code, packages, datasets, models, secrets | Ignored env file; secret scans; dependency audits; provenance |

Detail: `docs/15_Security_and_Privacy/04_THREAT_MODEL.md` (SEC-TM).

## 4. Component responsibilities

| Component | Zone | Responsibility | Must not |
|---|---|---|---|
| `C-WEB` | Presentation | Next.js app shell, routing, shared store wiring, session view | Open SQLite; connect to MQTT; compute safety decisions |
| `C-RC` | Presentation | Panels, forms, tables, status chips, loading/empty/error states | Treat visibility as authorisation; edit server state locally |
| `C-DT` | Presentation | Three.js rover model and indicators from server events | Compute position; set device state; show simulated data as measured |
| `C-API` | Backend | REST routers M01–M22, Pydantic validation, role check, WebSocket endpoint | Call `C-MQTT` directly; hold business rules |
| `C-AUTH` | Backend | Login, token issue/verify, role check | Store plain passwords; authorise by UI state |
| `C-SVC` | Backend | Use-case orchestration, transaction scope, calling domain rules and integrations | Build SQL strings; touch HTTP objects |
| `C-DOM` | Backend | Safety interlocks, command state rules, irrigation thresholds/limits, alert cooldown, role rules, range checks | Perform I/O |
| `C-DB` | Backend | SQLAlchemy models, repositories, queries, migrations, SQLite pragmas | Contain business rules; serve the browser |
| `C-SQLITE` | Backend | Single database file `FarmTwin.db` | Be web-served; be opened by AI service or firmware |
| `C-MQTT` | Backend | Subscribe telemetry/status/ack/event, publish commands, reconnect with backoff | Block the event loop; accept unvalidated payloads into services |
| `C-BROKER` | Communication | Authenticate clients, ACL, route MQTT | Anonymous access; cross-device topic use |
| `C-FW` | Edge | Sensor reading, command validation, actuator control, interlocks, ACK, events | Depend on backend for safety; auto-resume after stop |
| `C-SENSE` / `C-ACT` | Edge | Physical measurement and actuation; E-stop power cut | Exceed 3.3V on ESP32 inputs; use chemical actuators |
| `C-AIREST` | AI bridge (backend) | Validate inputs, call AI service, validate output, store results with metadata | Let AI write the database; trigger actuators |
| `C-AISERV` | AI | Image classification/detection with confidence and abstain | Write DB; return a diagnosis without confidence and limits |
| `C-FERT` | AI | Deterministic fertilizer rules with required inputs | Invent missing soil data; prescribe chemicals |
| `C-KB` | AI | Read verified advisory entries by crop and issue | Generate free text; return unverified entries |
| `C-MODELS` | AI | Load registered model files by name and version | Load unregistered or unchecksummed files |
| `C-FILES` | Backend/AI | Store uploaded images, model files and KB files | Be web-served; allow path traversal |
| `C-OBS` | Backend | Security/audit events, logs, health checks | Log secrets or tokens |
| `C-SIM` | Dev | Publish schema-valid simulated telemetry and ACK, inject faults | Send `measured`; publish to another device's topic |
| `C-COLAB` | Dev | Dataset checks and model training (offline) | Run in the demo path |

Dependency rules:

1. `C-API` calls `C-SVC`; it never calls `C-MQTT` or `C-DB` business flows directly.
2. `C-AIREST` is the only path to the AI service.
3. The AI service never writes `C-SQLITE`.
4. `C-FW` safety works without the backend or network.
5. The browser never connects directly to SQLite or to the MQTT broker.
6. A physical command passes `C-AUTH` (role), `C-DOM` (validation, interlocks, replay), `C-CMD` (state), MQTT, then `C-FW` (local validation, limits).

## 5. Technical decisions

| Decision | Choice | Status |
|---|---|---|
| Backend style | Modular monolith in one FastAPI process | Proposed design |
| Internal layering | Router → application service → domain → repository → model | Proposed design |
| AI service | Separate local FastAPI process on localhost:8001 | Proposed design (DEC-009 pending) |
| Frontend serving | Next.js server on port 3000 or static export served by FastAPI on port 8000 | Pending decision (DEC-008) |
| Database | SQLite only, SQLAlchemy ORM, controlled migrations | Approved baseline (ADR-001) |
| Realtime link | FastAPI native WebSocket `/ws` | Proposed design (DEC-006 pending) |
| MQTT | Paho-MQTT client in a background thread, Mosquitto broker | Approved stack; broker host DEC-003 pending |
| Simulator | Python script, same MQTT schema | Proposed design (DEC-005 pending) |
| Password hash | Argon2id or bcrypt | Pending decision (DEC-012) |
| Security tools | Gitleaks, Bandit, pip-audit, npm audit, OWASP ZAP baseline | Pending decision (DEC-013) |
| File storage | Protected local folder for images and model artifacts; metadata in SQLite | Approved baseline (ADR-001, DBR-01) |

## 6. Dependencies

| Component | Depends on | Required for |
|---|---|---|
| `C-WEB` / `C-RC` / `C-DT` / `C-MAP` / `C-CH` | `C-API`, `C-WS` | Dashboard, Twin, map and charts |
| `C-API` | `C-AUTH`, `C-SVC`, `C-OBS`, `C-WS` | All API routes |
| `C-SVC` | `C-DOM`, `C-DB`, `C-MQTT`, `C-WS`, `C-FILES`, `C-AIREST` | Use cases M01–M22 |
| `C-DB` | `C-SQLITE` | Persistence |
| `C-MQTT` | `C-BROKER` | Device communication |
| `C-AIREST` | `C-AISERV` (HTTP localhost:8001) | M19–M22 |
| `C-AISERV` | `C-MODELS`, `C-KB`, `C-FILES` | Inference, fertilizer, advisory |
| `C-FW` | `C-BROKER`, `C-SENSE`, `C-ACT`, rover power | Field operation |
| `C-SIM` | `C-BROKER` | Development and tests before hardware |
| `C-BROKER` | Local host, password file, ACL file | MQTT routing |

External dependencies: Python runtime, Node.js toolchain, Mosquitto, Mermaid renderer (diagram validation only). Versions are pinned at implementation; no version is claimed here.

## 7. Interfaces

| Interface | Components | Format | Direction | Auth | Validation |
|---|---|---|---|---|---|
| I-REST | `C-WEB` → `C-API` | JSON over HTTP(S) | Request/response | Bearer token; role per route | `C-API` schema; `C-DOM` rules |
| I-WS | `C-WS` ↔ `C-WEB` | JSON events over WebSocket `/ws` | Bidirectional | Token before subscribe | `C-WS`, `C-AUTH` |
| I-DB | `C-DB` → `C-SQLITE` | SQLAlchemy ORM | Read/write | Process access | `C-DB`; SQLite constraints |
| I-MQTT | `C-MQTT`/device ↔ `C-BROKER` | MQTT v1 JSON payloads | Bidirectional | Per-client credentials, ACL | `C-INGEST`; `C-FW` |
| I-AI | `C-AIREST` → `C-AISERV` | JSON / multipart over HTTP localhost | Request/response | `FT_AI_TOKEN` | `C-AIREST`; AI service |
| I-FILES | backend / AI service ↔ `C-FILES` | Filesystem | Read/write | Process access | Upload checks (SEC-335); model registry (SEC-337) |
| I-SENSOR / I-ACTUATOR | `C-SENSE`/`C-ACT` ↔ `C-FW` | Electrical signals / PWM / digital | In / out | Physical | `C-FW`; hardware E-stop |
| I-LOG | backend components → `C-OBS` | Structured logs / DB records | Input | Internal | `C-OBS` |
| I-HEALTH | `C-MON` → `C-API` | JSON `/health` | Response | Local | `C-MON` |

## 8. Data flow

| Flow | Path | Data class |
|---|---|---|
| Telemetry | Device/`C-SIM` → `C-BROKER` → `C-MQTT` → `C-INGEST` (`C-SVC`) → `C-DB` + `C-STATE` → `C-WS` → `C-WEB`, `C-DT` | Measured or simulated telemetry |
| Command | `C-WEB` → `C-API` → `C-CMD` (`C-SVC`) → `C-DOM` safety check → `C-BROKER` → `C-FW` → ACK → `C-MQTT` → `C-CMD` → `C-WS` → `C-WEB` | User command; device ACK |
| Auto irrigation | `C-INGEST` → `C-IRR` → `C-DOM` safety → `C-CMD` → pump command | Estimated decision from telemetry |
| Safety stop | `C-FW` → event → `C-MQTT` → `C-SAFE` → alert + state | Device event; verified physical state |
| AI image | `C-WEB` → `C-API` → `C-AIREST` → `C-AISERV` → `C-DB`/`C-FILES` → `C-WEB` | User upload; AI result |
| Fertilizer | `C-WEB` → `C-API` → `C-AIREST` → `C-FERT` → `C-DB` → `C-WEB` | User structured input; rule-based recommendation |
| Advisory | `C-WEB` → `C-API` → `C-AIREST` → `C-KB` → stored entry → `C-WEB` | Stored verified advisory |
| History and export | `C-DB` → `C-API` → `C-WEB` / `C-CH`; export file | Stored records with source and UTC time |

Detail: `07_Data_Flow_Architecture.md`.

## 9. Security considerations

1. Trust boundaries follow the threat model (TB-01..TB-06). Every boundary crossing has authentication, validation or physical protection.
2. Presentation is untrusted input. Hiding a control is never authorisation; the backend checks role on every route (`SEC-303`).
3. `C-FW` validates every command again: known type, allowed parameters, range, expiry, replay and interlocks (`SEC-318`, `SEC-312`).
4. The E-stop cuts actuator power in hardware. Link loss and command timeout stop actuators. No auto-resume (`SEC-320..322`).
5. Simulated telemetry cannot be labelled `measured`, and the simulator cannot drive the rover topics (`SEC-343`, `SEC-344`).
6. The AI path has no actuator or chemical-treatment connection (`SEC-340`).
7. Database access is only through `C-DB`. The SQLite file and backups are protected and not web-served (`SEC-330`).
8. Full control status: `docs/15_Security_and_Privacy/05_SECURITY_ARCHITECTURE.md`. Baseline controls SEC-001..SEC-300 are not mapped (BLK-01). No control is claimed as implemented or verified.

## 10. Error and failure handling

| Failure | High-level behaviour |
|---|---|
| Backend unavailable | Browser shows disconnected state; rover firmware stops actuators on link loss |
| Broker unavailable | Backend health reports degraded; commands fail clearly; device last will marks offline if link lost |
| Database error | Transaction rollback; generic API error; server log detail; no state change |
| AI service unavailable | 503 with clear message; no partial result stored |
| Device offline | Commands blocked; alert raised; controls disabled |
| Command timeout | Command failed; stop command published; alert if required |
| WebSocket drop | Client reconnects with backoff and re-subscribes |
| Invalid input | 4xx; no state change; error logged |
| E-stop active | Hardware power cut; server state reflects it; no auto-resume; safe controls disabled |

Detail: `01_System_Architecture_Overview.md` Section 10 and `03_Low_Level_Architecture.md`.

## 11. Limitations

1. Single-process backend on one laptop. No high availability. The backend is not in the safety path.
2. SQLite has one writer in this design. Volume and concurrency limits must be tested.
3. The AI service is local and optional for the demo flow; an AI outage does not stop the rest of the system.
4. Rover movement and positioning are not precise and are not claimed beyond GPS with accuracy and command/ACK state.
5. Hardware is provisional. All ratings and wiring are `To be verified`.
6. The numbered-tree Batch 3 documents reference FT-DOC sources; conflicting content must not be created. FT-DOC sources stay in the repository as reference.

## 12. Design assumptions

| Ref | Assumption |
|---|---|
| ASM-002 | Windows laptop, 8 GB RAM |
| ASM-003 | No hardware yet; simulator first |
| ASM-004 | Simulator uses the same MQTT schema as the planned firmware |
| ASM-012 | Local AI inference fits in 8 GB RAM (to be verified) |
| ASM-015 | No guaranteed internet at the demo |
| — | One backend process owns `FarmTwin.db` during a run |
| — | Six trust boundaries (TB-01..TB-06) match the threat model |

## 13. Acceptance criteria

| ID | Criterion | Verification |
|---|---|---|
| AC-HLD-01 | The diagram shows all 15 logical components in the correct zones | Diagram review |
| AC-HLD-02 | Trust boundaries TB-01..TB-06 match the threat model | Cross-document check |
| AC-HLD-03 | No path exists from browser to SQLite, from AI service to SQLite, or from AI service to actuators | Architecture review |
| AC-HLD-04 | The physical command path shows backend auth, domain safety checks and firmware validation | Diagram and text review |
| AC-HLD-05 | Data-flow table is consistent with ARCH-07 and ARCH-08 | Consistency check |
| AC-HLD-06 | All open decisions are `Pending decision` and match FT-PM-03 | Register comparison |

## 14. References

| Reference | Path |
|---|---|
| System architecture overview | `02_System_Architecture/01_System_Architecture_Overview.md` |
| Low-level architecture | `02_System_Architecture/03_Low_Level_Architecture.md` |
| Component architecture | `02_System_Architecture/06_Component_Architecture.md` |
| Data flow architecture | `02_System_Architecture/07_Data_Flow_Architecture.md` |
| Communication architecture | `02_System_Architecture/08_Communication_Architecture.md` |
| Deployment architecture | `02_System_Architecture/09_Deployment_Architecture.md` |
| Technology stack | `02_System_Architecture/04_Technology_Stack.md` |
| Architecture decision records | `02_System_Architecture/05_Architecture_Decision_Records.md` |
| Source architecture documents | `docs/03_System_Architecture/FT-DOC-09, FT-DOC-11, FT-DOC-12` |
| Threat model | `docs/15_Security_and_Privacy/04_THREAT_MODEL.md` |
| Security architecture | `docs/15_Security_and_Privacy/05_SECURITY_ARCHITECTURE.md` |
| Architecture diagram index | `02_System_Architecture/10_Architecture_Diagrams.md` |

## 15. Status

`Draft – for review`. No part is `Implemented` or `Tested`.
