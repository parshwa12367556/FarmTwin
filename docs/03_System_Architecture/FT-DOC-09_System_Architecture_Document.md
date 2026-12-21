# FT-DOC-09 – System Architecture Document

| Field | Value |
|---|---|
| Document ID | FT-DOC-09 |
| Title | System Architecture Document |
| Version | 0.3.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (Batch 3) |
| 0.2.0 | 2026-12-21 | Developer | Recorded ADR-001: SQLite only, SQLAlchemy ORM, controlled migrations; closed DEC-004 |
| 0.3.0 | 2026-12-21 | Developer | Updated frontend to Next.js, React, TypeScript, CSS; added database row (ADR-001 final stack) |

## 1. Purpose

This document gives the top-level system architecture of FarmTwin: the parts, their responsibilities and how they connect. Detailed design is in FT-DOC-10 (hardware), FT-DOC-11 (software), FT-DOC-12 (IoT), FT-DOC-15..19 (data flow and UML) and FT-DOC-20 (deployment). All parts are `Proposed design` unless marked otherwise.

## 2. Architecture principles

| ID | Principle | Reason |
|---|---|---|
| AP-01 | One data path for simulated and real devices | Same MQTT schema for simulator and firmware; swap the source without changing the dashboard (OBJ-13). |
| AP-02 | Safety is local first | Firmware enforces interlocks; the backend repeats them as a second layer. Stop is the safe state. |
| AP-03 | Honest state labels | Every value carries measured or simulated; every command carries sent, acknowledged or failed. |
| AP-04 | Modular monolith for the backend | One FastAPI process keeps the project small for one developer. AI runs as a separate local service. |
| AP-05 | Offline-first demo | No internet needed at demo time (NFR-REL-06). |
| AP-06 | Traceability by ID | Modules, components, requirements and tests use IDs from FT-PM-02. |
| AP-07 | No unverified claims | Ratings, targets and AI results stay `To be verified` until measured. |
| AP-08 | Local tools on 8 GB | SQLite, local Mosquitto, local model files; heavy training on Colab only. |

## 3. System context

```mermaid
flowchart LR
    OP["Operator / Farmer"] -->|browser| WEB["Dashboard (Next.js, React, TypeScript, CSS; Chart.js, Three.js, Leaflet)"]
    ADM["Administrator"] -->|browser| WEB
    WEB <-->|HTTP REST + WebSocket| API["FarmTwin Backend (FastAPI + SQLAlchemy + SQLite)"]
    API <-->|Paho-MQTT| BRK["Mosquitto MQTT Broker"]
    BRK <-->|MQTT| FW["Rover Firmware (ESP32, Arduino framework)"]
    BRK <-->|MQTT, same schema| SIM["Telemetry Simulator (Python)"]
    API <-->|HTTP localhost| AI["AI Service (disease, pest, deficiency, fertilizer, advisory)"]
    API --- DB[("SQLite database")]
    COL["Google Colab training"] -.->|model files exported manually| AI
    FW --- HW["Sensors, motors, pump, power (proposed hardware)"]
```

Figure FT-DOC-09-1: System context. Source: `diagrams/FT-DOC-09_Fig-1.mmd`.

## 4. Logical layers

| Layer | Parts | Responsibility |
|---|---|---|
| Field (hardware) | Sensors, motors, pump, power, emergency stop | Physical measurement and safe actuation (FT-DOC-10) |
| Edge firmware | ESP32 firmware `C-FW` | Read sensors, publish telemetry, accept commands, check interlocks, send ACK, publish events |
| Communication | Mosquitto `C-BROKER`, Paho client `C-MQTT`, WebSocket `C-WS` | Move telemetry, commands, ACK and events between device and backend; push live updates to browser |
| Backend services | FastAPI app: `C-API`, `C-AUTH`, `C-INGEST`, `C-CMD`, `C-IRR`, `C-ALERT`, `C-SAFE`, `C-STATE`, `C-DB` | Validate, store, decide, enforce safety, track state (FT-DOC-11) |
| AI services | `C-AISERV`, `C-FERT`, `C-KB`, `C-MODELS` in the local AI service | Inference with confidence and abstain; fertilizer rules; sourced advisory |
| Presentation | `C-WEB`, `C-DT`, `C-MAP`, `C-CH` | Show live state, controls, charts, map and Digital Twin |
| Offline tools | `C-SIM`, `C-COLAB` notebooks | Simulated telemetry for development; model training |

## 5. Component overview

Component IDs are defined here and used in FT-DOC-11, FT-DOC-12, FT-DOC-15, FT-DOC-19, FT-DOC-20.

| Component | Name | Runs in | Main responsibility |
|---|---|---|---|
| C-FW | Rover firmware | ESP32 DevKit V1 | Sensor reading, movement, pump, interlocks, MQTT, ACK, events |
| C-SIM | Telemetry simulator | Dev laptop (Python) | Publish schema-valid telemetry and ACK, inject faults |
| C-BROKER | MQTT broker | Dev laptop (Mosquitto) | Route MQTT messages with per-device authentication |
| C-MQTT | MQTT client | Backend | Subscribe telemetry/status/ack/event, publish commands |
| C-INGEST | Telemetry ingest | Backend | Validate, normalize, store telemetry; update live state |
| C-CMD | Command service | Backend | Create, publish and time out commands; track command state |
| C-IRR | Irrigation rule engine | Backend | Threshold and manual irrigation decisions with limits |
| C-SAFE | Safety interlock service | Backend | Refuse unsafe commands; record safety events; no auto-resume |
| C-ALERT | Alert engine | Backend | Threshold, fault and safety alerts with cooldown |
| C-STATE | Live state store | Backend | Latest snapshot per device for API, WebSocket and Digital Twin |
| C-WS | WebSocket manager | Backend | Broadcast state events to dashboard clients |
| C-AUTH | Authentication and authorization | Backend | Login, tokens, roles |
| C-API | REST API | Backend | HTTP endpoints for all modules |
| C-DB | Data layer | Backend | SQLAlchemy models, queries, migrations |
| C-AIREST | AI bridge | Backend | Call the AI service, validate responses, store results |
| C-AISERV | Inference API | AI service | Image classification and detection with abstain |
| C-FERT | Fertilizer engine | AI service | Structured input validation and rule-based recommendation |
| C-KB | Advisory knowledge base | AI service | Read verified advisory entries by crop and issue |
| C-MODELS | Model registry | AI service | Load model files by name and version |
| C-WEB | Dashboard shell | Browser | Views, navigation, role-aware UI |
| C-DT | Digital Twin view | Browser | Three.js rover model and indicators |
| C-MAP | Map view | Browser | Leaflet position, accuracy circle, track |
| C-CH | Charts | Browser | Chart.js time-series and summary charts |
| C-COLAB | Training notebooks | Google Colab | Dataset prep checks and model training (offline) |

## 6. Runtime flows (summary)

| Flow | Path | Detail |
|---|---|---|
| Telemetry | C-FW or C-SIM → C-BROKER → C-MQTT → C-INGEST → C-DB + C-STATE → C-WS → C-WEB, C-DT | FT-DOC-18, S2 |
| Command | C-WEB → C-API → C-CMD → C-SAFE check → C-BROKER → C-FW → ACK → C-MQTT → C-CMD → C-WS → C-WEB | FT-DOC-18, S3 |
| Auto irrigation | C-INGEST → C-IRR → C-SAFE check → C-CMD → pump command | FT-DOC-18, S5 |
| Safety stop | C-FW obstacle/interlock → event → C-MQTT → C-SAFE → alert + state | FT-DOC-18, S4, S8 |
| AI image | C-WEB → C-API → C-AIREST → C-AISERV → result stored → C-WEB | FT-DOC-18, S6 |
| Fertilizer | C-WEB → C-API → C-AIREST → C-FERT → validation → result stored → C-WEB | FT-DOC-18, S7 |
| Advisory | C-WEB → C-API → C-AIREST → C-KB → sourced entry → C-WEB | FT-DOC-18, S7 |

## 7. Source-of-truth rules

| Data | Source of truth | Rule |
|---|---|---|
| Sensor reading | Device (measured) or simulator (simulated) | Never changed by backend; stored with source label |
| Device online state | C-STATE from heartbeat/LWT | Not set by the user |
| Command state | C-CMD | Changes only on publish, ACK, timeout or safety stop |
| Actuator actual state | Device report (measured on hardware) | Command "on" is not proof the pump is on |
| Movement position | GPS report (measured) | Command or ACK is not a position |
| Alert state | C-ALERT | Open, acknowledged, cleared |
| AI result | C-AIREST + C-DB | Includes confidence, abstain, model version |
| Advisory text | C-KB | Only stored verified entries, with citation |
| Thresholds/settings | C-DB | Edited through C-API with validation |
| Digital Twin state | C-STATE events | Mirrors reported state; does not measure |

**Estimated vs measured movement.** A movement command and its ACK are evidence of a request and a device reply, not a position. The Digital Twin shows movement state from command/ACK. Position comes only from GPS and is shown with accuracy. Wheel rotation in the 3D view is visual only (FT-DOC-13).

## 8. Safety architecture (defense in depth)

| Layer | What it does | Where |
|---|---|---|
| L1 – Physical | Latching emergency stop cuts actuator power; master battery disconnect; fuses | Hardware (FT-DOC-10) |
| L2 – Firmware | Obstacle stop, low-battery stop, tank-empty pump block, command timeout stop, no auto-resume | C-FW |
| L3 – Backend | Interlock checks before publishing actuator commands; marks unsafe commands stopped; raises alerts | C-SAFE, C-CMD |
| L4 – Presentation | E-stop state and fault state visible; unsafe controls disabled | C-WEB, C-DT |

L1 and L2 work without the network. L3 and L4 add visibility and a second check. No chemical actuation exists in any layer.

## 9. Technology mapping

| Requirement area | Technology | Status |
|---|---|---|
| Frontend | Next.js, React, TypeScript, CSS; Chart.js, Three.js, Leaflet (ADR-001) | Approved baseline |
| Backend | Python, FastAPI, SQLAlchemy ORM, SQLite only (ADR-001); controlled migrations | Approved baseline |
| Database | SQLite only, single file `FarmTwin.db`; foreign keys on, WAL mode where suitable, controlled migrations (ADR-001, DBR-01..DBR-10) | Approved baseline |
| IoT | MQTT, Mosquitto, Paho-MQTT, WebSocket | Approved baseline |
| Firmware | ESP32 DevKit V1, Arduino framework | Approved baseline |
| AI | Python, Colab, PyTorch or TensorFlow (DEC-002), MobileNetV3-class CNN, YOLOv8n, Random Forest/XGBoost | Approved baseline / Pending decision |
| AI serving | Separate local FastAPI service on localhost (proposed, DEC-009) | Pending decision |
| Frontend serving | Next.js production server on a local port, or Next.js static export served by FastAPI (proposed, revised DEC-008) | Pending decision |

## 10. Module to component map

| Module | Components |
|---|---|
| M01 | C-API, C-AUTH, C-DB |
| M02 | C-API, C-CMD, C-STATE, C-DB |
| M03 | C-WEB, C-WS, C-API, C-STATE |
| M04, M05 | C-INGEST, C-ALERT, C-DB, C-API, C-CH |
| M06 | C-CMD, C-SAFE, C-MQTT, C-API |
| M07 | C-INGEST, C-API, C-MAP |
| M08 | C-IRR, C-SAFE, C-CMD, C-DB |
| M09 | C-INGEST, C-IRR, C-ALERT, C-DB |
| M10 | C-INGEST, C-ALERT, C-SAFE |
| M11 | C-WS, C-STATE, C-DT |
| M12 | C-MQTT, C-INGEST, C-CMD, C-BROKER |
| M13 | C-ALERT, C-WS, C-API |
| M14 | C-API, C-DB, C-CH |
| M15 | C-API, C-DB |
| M16 | C-API, C-DB |
| M17 | C-SAFE, C-CMD, C-ALERT, C-FW |
| M18 | C-SIM, C-INGEST, C-API |
| M19, M20 | C-AIREST, C-AISERV, C-MODELS |
| M21 | C-AIREST, C-AISERV, C-FERT, C-MODELS |
| M22 | C-AIREST, C-KB |

## 11. Constraints and quality attributes

| Attribute | Requirement | Architecture response |
|---|---|---|
| Reliability | NFR-REL-01..06 | SQLite commits, offline flag, command timeout, offline demo assets |
| Security | NFR-SEC-01..07 | JWT roles, per-device MQTT credentials, validation, env secrets |
| Performance | NFR-PERF-01..06 | Local broker, single process, indexed timestamps, low-poly Twin, local small models |
| Usability | NFR-USE-01..06 | Source labels, command state, confidence display, responsive layout |
| Maintainability | NFR-MAINT-01..05 | Module-to-component map, ID scheme, runtime settings |
| Compatibility | NFR-COMP-01..05 | Approved stack, shared schema, pinned dependencies |

## 12. Open items

| Ref | Item | Affected part |
|---|---|---|
| DEC-002 | Training framework | C-AISERV, C-MODELS |
| DEC-003 | Broker host (local vs cloud) | C-BROKER |
| DEC-005 | Simulator approach | C-SIM |
| DEC-006 | WebSocket transport method | C-WS |
| DEC-007 | User role model | C-AUTH |
| DEC-008 | Frontend serving method | C-WEB |
| DEC-009 | AI inference location | C-AISERV |
| DEC-010 | Hardware purchase timing | Field layer |
| OQ-005, OQ-006 | Battery and motor ratings | Field layer |

## 13. Traceability

| Objective | Architecture part | Document |
|---|---|---|
| OBJ-01, OBJ-02 | Sensor layer, C-INGEST, C-WEB | FT-DOC-10, FT-DOC-11 |
| OBJ-03 | C-CMD, C-SAFE, C-FW, safety layers | FT-DOC-11, FT-DOC-17, FT-DOC-18 |
| OBJ-04 | GPS ingest, C-MAP | FT-DOC-11 |
| OBJ-05, OBJ-06 | C-IRR, C-SAFE, power hardware | FT-DOC-10, FT-DOC-11 |
| OBJ-07 | C-DT, C-WS, C-STATE | FT-DOC-13 (Batch 6) |
| OBJ-08..OBJ-12 | C-AIREST, C-AISERV, C-FERT, C-KB | FT-DOC-14 (Batch 6), FT-DOC-41, FT-DOC-42 |
| OBJ-13 | MQTT path, C-SIM, shared schema | FT-DOC-12 |
| OBJ-14 | FT-PM-02 rules | FT-PM-02 |
