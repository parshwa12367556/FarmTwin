# FT-DOC-19 – UML Component Diagram

| Field | Value |
|---|---|
| Document ID | FT-DOC-19 |
| Title | UML Component Diagram |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (Batch 3) |
| 0.2.0 | 2026-12-21 | Developer | Recorded ADR-001 (SQLite only); closed DEC-004 in open items |

## 1. Purpose

This document shows the software components of FarmTwin, their interfaces and dependencies. Component IDs match FT-DOC-09 and FT-DOC-11. Module IDs are in parentheses. All parts are `Proposed design`.

## 2. Component diagram

```mermaid
flowchart TB
    subgraph FE["Frontend (browser)"]
        C_WEB["C-WEB Dashboard shell (M03)"]
        C_DT["C-DT Digital Twin (M11)"]
        C_MAP["C-MAP Map view (M07)"]
        C_CH["C-CH Charts (M04, M05, M10, M14)"]
    end
    subgraph BE["Backend process: farmtwin-api"]
        C_API["C-API REST routers (all modules)"]
        C_AUTH["C-AUTH Auth (M01)"]
        C_STATE["C-STATE Live state (M03, M11)"]
        C_WS["C-WS WebSocket (M03, M11)"]
        C_MQTT["C-MQTT MQTT client (M12)"]
        C_INGEST["C-INGEST Telemetry ingest (M04, M05, M07, M09, M10)"]
        C_CMD["C-CMD Command service (M06, M08)"]
        C_SAFE["C-SAFE Safety interlocks (M17)"]
        C_IRR["C-IRR Irrigation rules (M08, M09)"]
        C_ALERT["C-ALERT Alert engine (M13, M17)"]
        C_AIREST["C-AIREST AI bridge (M19-M22)"]
        C_DB["C-DB Data layer (all modules)"]
    end
    subgraph AI["AI service process: farmtwin-ai"]
        C_AISERV["C-AISERV Inference (M19, M20, M21)"]
        C_FERT["C-FERT Fertilizer rules (M21)"]
        C_KB["C-KB Advisory KB (M22)"]
        C_MODELS["C-MODELS Model registry (M19-M21)"]
    end
    subgraph EDGE["Edge / devices"]
        C_FW["C-FW ESP32 firmware (M06, M08, M12, M17)"]
        C_SIM["C-SIM Simulator (M18)"]
    end
    INFRA["C-BROKER Mosquitto (M12)"]
    DB[("SQLite file")]
    MODELFILES[("Model files + KB files")]

    C_WEB -->|"REST: JSON, Bearer token"| C_API
    C_WEB <-->|"WebSocket events"| C_WS
    C_DT <-->|state events| C_WS
    C_MAP -->|"REST: GPS history"| C_API
    C_CH -->|"REST: history, summary"| C_API
    C_API --> C_AUTH
    C_API --> C_DB
    C_API --> C_CMD
    C_API --> C_IRR
    C_API --> C_ALERT
    C_API --> C_AIREST
    C_API --> C_STATE
    C_API -->|settings, devices| C_DB
    C_MQTT -->|"interface: I-MQTT (topics v1)"| INFRA
    C_MQTT --> C_INGEST
    C_MQTT --> C_CMD
    C_INGEST --> C_DB
    C_INGEST --> C_STATE
    C_INGEST --> C_ALERT
    C_INGEST --> C_IRR
    C_IRR --> C_SAFE
    C_CMD --> C_SAFE
    C_SAFE --> C_CMD
    C_CMD --> C_MQTT
    C_ALERT --> C_DB
    C_STATE --> C_WS
    C_CMD --> C_WS
    C_ALERT --> C_WS
    C_AIREST -->|"interface: I-AI (HTTP localhost:8001)"| C_AISERV
    C_AIREST --> C_FERT
    C_AIREST --> C_KB
    C_AIREST --> C_DB
    C_AISERV --> C_MODELS
    C_KB --> MODELFILES
    C_MODELS --> MODELFILES
    INFRA -->|"interface: I-MQTT"| C_FW
    INFRA -->|"interface: I-MQTT"| C_SIM
    C_FW --- HW["Sensors, motors, pump, E-stop"]
    C_DB --> DB
```

Figure FT-DOC-19-1: Component diagram. Source: `diagrams/FT-DOC-19_Fig-1.mmd`.

## 3. Component interfaces

| Interface | Between | Protocol / form | Notes |
|---|---|---|---|
| I-REST | C-WEB, C-MAP, C-CH → C-API | HTTP JSON over localhost:8000 | Bearer token, role check; endpoint detail in FT-DOC-24 |
| I-WS | C-WS ↔ C-WEB, C-DT | WebSocket `/ws` | Event detail in FT-DOC-26 |
| I-MQTT | C-MQTT, C-FW, C-SIM ↔ C-BROKER | MQTT v3.1.1/v5 topics v1 | Detail in FT-DOC-25; per-device credentials |
| I-AI | C-AIREST → C-AISERV, C-FERT, C-KB | HTTP JSON localhost:8001 | Detail in FT-DOC-41 |
| I-DB | C-DB → SQLite | SQLAlchemy | Table detail in FT-DOC-21, FT-DOC-23 |
| I-FILES | C-MODELS, C-KB → files | Local filesystem | Model name and version in metadata |
| I-HW | C-FW → sensors and actuators | GPIO, ADC, UART, PWM | Detail in FT-DOC-30, FT-DOC-33 |

## 4. Component responsibilities and FR links

| Component | FR items | NFR items |
|---|---|---|
| C-WEB | FR-M03-01..05, FR-M14-01, FR-M15-01..04 | NFR-USE-01..06 |
| C-DT | FR-M11-01..06 | NFR-PERF-04, NFR-USE-02 |
| C-MAP | FR-M07-02, FR-M07-03, FR-M07-05 | NFR-REL-06 |
| C-CH | FR-M04-02, FR-M05-02, FR-M10-02, FR-M14-01..03 | NFR-USE-06 |
| C-API | All module routes | NFR-SEC-03, NFR-SEC-05 |
| C-AUTH | FR-M01-01..05 | NFR-SEC-01, NFR-SEC-02 |
| C-INGEST | FR-M04-01, FR-M05-01, FR-M05-04, FR-M07-01, FR-M07-04, FR-M09-01, FR-M10-01, FR-M10-05, FR-M12-05 | NFR-DATA-01, NFR-DATA-02 |
| C-CMD | FR-M06-01..03, FR-M06-06, FR-M12-06 | NFR-REL-03 |
| C-SAFE | FR-M06-04, FR-M06-05, FR-M08-03, FR-M08-06, FR-M10-04, FR-M17-01..06 | NFR-REL-04 |
| C-IRR | FR-M08-01, FR-M08-04, FR-M08-05 | — |
| C-ALERT | FR-M13-01..06 | — |
| C-STATE | FR-M03-01, FR-M02-02 | NFR-PERF-01 |
| C-WS | FR-M03-04, FR-M12-07 | NFR-PERF-01 |
| C-MQTT | FR-M12-01..04, FR-M12-06, FR-M12-07 | NFR-REL-02 |
| C-AIREST | FR-M19-03..05, FR-M20-03..06, FR-M21-05, FR-M22-05 | NFR-DATA-04 |
| C-AISERV | FR-M19-01..03, FR-M20-01..04, FR-M21-01 | — |
| C-FERT | FR-M21-02, FR-M21-03, FR-M21-04, FR-M21-06 | — |
| C-KB | FR-M22-01..04, FR-M22-06 | — |
| C-MODELS | FR-M19-04, FR-M20-05 | — |
| C-FW | FR-M06-04, FR-M17-01, FR-M17-04, FR-M17-05 | HR-01..12 |
| C-SIM | FR-M18-01, FR-M18-04 | NFR-COMP-03 |
| C-BROKER | FR-M12-01, FR-M12-03 | NFR-SEC-04 |

## 5. Dependency rules

1. C-API calls services, never C-MQTT directly.
2. C-SAFE has no database writes of its own; C-CMD and C-ALERT persist via C-DB.
3. C-AIREST is the only path from the backend to the AI service.
4. C-WEB, C-DT and C-MAP never call MQTT or the AI service directly.
5. The AI service never writes to the backend database.
6. C-FW does not depend on the backend for safety: interlocks work on the device alone.

## 6. Open items

| Ref | Item |
|---|---|
| DEC-009 | AI service as separate process vs in-process |
| DEC-006 | WebSocket method |
| DEC-008 | Frontend serving method |
