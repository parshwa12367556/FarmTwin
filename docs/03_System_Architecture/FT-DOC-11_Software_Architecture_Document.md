# FT-DOC-11 – Software Architecture Document

| Field | Value |
|---|---|
| Document ID | FT-DOC-11 |
| Title | Software Architecture Document |
| Version | 0.3.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (Batch 3) |
| 0.2.0 | 2026-12-21 | Developer | Recorded ADR-001: SQLite only, SQLAlchemy ORM, controlled migrations |
| 0.3.0 | 2026-12-21 | Developer | Updated frontend to Next.js, React, TypeScript, CSS per ADR-001 |

## 1. Purpose

This document describes the software architecture of the FarmTwin backend, AI service, frontend and simulator. Component IDs come from FT-DOC-09. Database and API details are in FT-DOC-21..27 (Batch 4). All parts are `Proposed design`. **No code is written yet.**

## 2. Architecture style

| Choice | Decision | Reason | Status |
|---|---|---|---|
| Backend style | Modular monolith in one FastAPI process | One developer; simple run and debug; 8 GB laptop | Proposed design |
| Internal layering | Router → Service → Repository → Model | Clear test seams; modules stay separate | Proposed design |
| AI service | Separate local FastAPI process on port 8001 | Model memory and dependencies stay out of the API process; models can restart alone (DEC-009) | Pending decision |
| Realtime link | WebSocket endpoint `/ws` | Native FastAPI support; no extra service (DEC-006) | Pending decision |
| Frontend | Next.js, React, TypeScript, CSS; Chart.js, Three.js, Leaflet | Approved baseline (ADR-001). Typed React app; Node toolchain for build. Serving method is DEC-008. | Approved baseline |
| Database | SQLite only (ADR-001); SQLAlchemy ORM; controlled migrations | Approved baseline: one file database for all modules; alternatives excluded | Approved baseline |
| MQTT client | Paho-MQTT in a background thread | Approved stack; runs beside FastAPI | Approved baseline |
| Simulator | Python script publishing the firmware schema | Full path test before hardware (DEC-005) | Pending decision |

## 3. Backend component view

```mermaid
flowchart TB
    subgraph API["FastAPI process: farmtwin-api"]
        R["C-API: REST routers M01-M22"]
        AU["C-AUTH: login, tokens, roles"]
        S["C-STATE: live snapshot store"]
        IG["C-INGEST: validate + store"]
        CM["C-CMD: command lifecycle + timeout"]
        SF["C-SAFE: interlock checks"]
        IR["C-IRR: irrigation rules"]
        AL["C-ALERT: alert engine"]
        WS["C-WS: WebSocket manager"]
        MQ["C-MQTT: Paho client"]
        AIR["C-AIREST: AI bridge"]
        DB["C-DB: SQLAlchemy + SQLite"]
    end
    WEB["C-WEB browser"] -->|REST| R
    R --> AU
    R --> DB
    R --> CM
    R --> IR
    R --> AL
    R --> AIR
    WS <-->|WebSocket| WEB
    MQ <-->|MQTT| BRK["C-BROKER Mosquitto"]
    MQ --> IG
    MQ --> CM
    IG --> DB
    IG --> S
    IG --> AL
    IG --> IR
    CM --> SF
    IR --> SF
    CM --> MQ
    SF --> CM
    AL --> WS
    S --> WS
    CM --> WS
    R --> WS
    AIR -->|HTTP localhost:8001| AIS["AI service"]
```

Figure FT-DOC-11-1: Backend and AI component view. Source: `diagrams/FT-DOC-11_Fig-1.mmd`.

## 4. Backend layers and rules

| Layer | Contents | Rules |
|---|---|---|
| API (routers) | One router file per module group; Pydantic request/response models | No business logic; role check on each route; validate input |
| Services | C-INGEST, C-CMD, C-SAFE, C-IRR, C-ALERT, C-STATE, C-AIREST | Own the rules; do not touch HTTP or SQL directly |
| Repositories | One repository per table group | All queries here; no raw SQL string building |
| Models | SQLAlchemy tables and Pydantic schemas | Store UTC timestamps; include source and schema version fields |
| Integrations | C-MQTT, C-WS, AI HTTP client | Use timeouts and catch errors; never block the event loop |

Background jobs in the same process (asyncio tasks or threads):

| Job | Action | Interval (proposed, TBD) |
|---|---|---|
| Command timeout monitor | Mark unacknowledged commands failed; publish stop | Based on command timeout in settings |
| Device offline monitor | Mark devices offline after missed heartbeat | Based on heartbeat timeout |
| Alert cooldown cleaner | Release suppressed alerts after cooldown | Every minute |
| Stale sensor monitor | Mark stale sensor values | Based on stale timeout |

## 5. Module to code mapping

Folder names map one-to-one to module IDs (NFR-MAINT-02).

| Module | Backend files (proposed) | Frontend view (proposed) |
|---|---|---|
| M01 | `modules/m01_auth/` | Login page |
| M02 | `modules/m02_devices/` | Device list and form |
| M03 | `modules/m03_dashboard/` | Main dashboard |
| M04 | `modules/m04_soil/` | Soil panel |
| M05 | `modules/m05_environment/` | Environment panel |
| M06 | `modules/m06_movement/` | Movement control panel |
| M07 | `modules/m07_gps/` | Leaflet map panel |
| M08 | `modules/m08_irrigation/` | Irrigation panel |
| M09 | `modules/m09_water/` | Tank and flow panel |
| M10 | `modules/m10_power/` | Battery and solar panel |
| M11 | `modules/m11_twin/` (state events only) | Three.js Twin view |
| M12 | `modules/m12_iot/` | Device connection status |
| M13 | `modules/m13_alerts/` | Alert list and banner |
| M14 | `modules/m14_history/` | Chart.js analytics page |
| M15 | `modules/m15_reports/` | Export buttons |
| M16 | `modules/m16_settings/` | Settings page |
| M17 | `modules/m17_safety/` | E-stop and fault panel |
| M18 | `simulator/` and `modules/m18_testing/` | Test status panel |
| M19 | `ai_service/` + `modules/m19_disease/` | Disease upload view |
| M20 | `ai_service/` + `modules/m20_pest/` | Pest upload view |
| M21 | `ai_service/` + `modules/m21_nutrient/` | Deficiency and fertilizer view |
| M22 | `ai_service/` + `modules/m22_advisory/` | Advisory view |

## 6. Proposed repository layout

```
FarmTwin/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/            # config, security, logging
│   │   ├── db/              # models, session, migrations
│   │   ├── integrations/    # mqtt_client, ws_manager, ai_client
│   │   ├── services/        # ingest, command, safety, irrigation, alert, state
│   │   └── modules/         # m01_auth ... m22_advisory (routers)
│   ├── tests/
│   └── requirements.txt
├── ai_service/
│   ├── app/
│   │   ├── main.py
│   │   ├── routers/         # disease, pest, deficiency, fertilizer, advisory
│   │   ├── models/          # model wrappers, abstain logic
│   │   ├── registry/        # model versions and metadata
│   │   └── kb/              # advisory entries
│   └── requirements.txt
├── frontend/                # Next.js app (TypeScript)
│   ├── app/                 # routes and pages per module view
│   ├── components/          # panels, Twin, map, charts, shared UI
│   ├── lib/                 # api.ts, ws.ts, store.ts, types.ts
│   ├── styles/              # CSS files
│   ├── public/              # static assets, offline map tiles (later)
│   ├── package.json
│   └── tsconfig.json
├── simulator/
│   └── sim_device.py
├── firmware/                # created in PH-13 (ESP32)
├── docs/
└── requirements.txt
```

Folders are a proposal. Create them only when the related phase starts.

## 7. Live state store and event fanout

C-STATE keeps one snapshot per device in memory:

| Field | Example content |
|---|---|
| device_id | Device identifier |
| online | true/false and last_seen |
| source | measured or simulated |
| sensors | Latest value, unit, timestamp per sensor |
| battery | Level, voltage, charging |
| pump | Reported pump state and command state |
| movement | Reported movement state, last command state |
| safety | E-stop state, active faults |
| alerts_open | Count of open alerts |

Rules:

1. Telemetry updates the snapshot, then C-WS broadcasts a `telemetry.update` event. The database write and the broadcast use the same validated record.
2. The snapshot is a cache. The database is the record. On restart, C-STATE reloads the latest stored values.
3. The Digital Twin reads only snapshot and event data. It never computes a position.

## 8. Frontend architecture

| Part | File (proposed) | Responsibility |
|---|---|---|
| Shell | `app/layout.tsx`, `app/page.tsx` | Routing between views, role-based menu, login state |
| Module views | `app/<view>/page.tsx` | One route per module view (M03..M22) |
| UI components | `components/` | Panels, forms, alert banner, shared UI |
| API client | `lib/api.ts` | Typed REST calls, token attach, error display |
| WebSocket client | `lib/ws.ts` | Connect, subscribe to device, auto-reconnect with backoff, update store |
| Client store | `lib/store.ts` | Latest snapshot per device, alert list, command state |
| Twin | `components/twin/` | Three.js scene, model parts, indicator updates |
| Map | `components/map/` | Leaflet map, marker, accuracy circle, track polyline |
| Charts | `components/charts/` | Chart.js time-series, min/max/avg |
| Types | `lib/types.ts` | Shared TypeScript types that mirror the API schemas |

Frontend rules:

1. Show the timestamp and source label on every live value (NFR-USE-02).
2. Disable or warn on controls when the device is offline, E-stop is active, or the role is viewer.
3. Show command state from the server event, not from local optimism.
4. Use one shared store so the dashboard, Twin and map show the same values.

## 9. AI service architecture

| Endpoint group (proposed) | Function | Abstain rule |
|---|---|---|
| `/v1/disease/predict` | Crop disease classification | Confidence below threshold, unsupported crop, or bad image |
| `/v1/pest/detect` | Pest detection and risk level | Low confidence or unsupported image; empty detection is not "no pest" |
| `/v1/deficiency/predict` | Nutrient deficiency classification | Low confidence or unsupported image |
| `/v1/fertilizer/recommend` | Rule-based fertilizer advice | Missing crop, growth stage or required soil fields |
| `/v1/advisory/query` | Sourced advisory lookup | No verified entry → "not available" |

Rules:

1. Every model response includes: label or detections, confidence, abstain flag, reason when abstaining, model name and version, limitation text.
2. C-MODELS loads model files by name and version from a local folder. Model files are produced on Colab and copied in manually.
3. C-FERT applies deterministic rules. It is not free text generation.
4. C-KB returns only stored entries with source citation and verification status.
5. The AI service does no database writes. C-AIREST stores results in the backend database.
6. Full API detail is in FT-DOC-41 (Batch 6).

## 10. Error handling and logging

| Case | Handling |
|---|---|
| Invalid API input | 422 response with field errors; no state change |
| Unauthorized or wrong role | 401 or 403; event logged |
| Unknown device | 404; event logged |
| Malformed MQTT message | Reject, log with topic and message ID; no retry |
| MQTT broker down | Backend keeps running; reconnects with backoff; health endpoint reports disconnected; commands fail with "broker unavailable" |
| AI service down | 503 from C-AIREST to the UI with a clear message; no partial result stored |
| Command timeout | Command marked failed; stop command published; alert if required |
| WebSocket client disconnect | Server drops client; client reconnects and re-subscribes |

Log rules: UTC timestamps, device ID, component ID and request or command ID in each log line. Secrets and passwords are never logged.

## 11. Configuration and secrets

| Setting | Source | Example variable (name only) |
|---|---|---|
| Database URL | env file | `FT_DB_URL` |
| Secret key | env file | `FT_SECRET_KEY` |
| MQTT host, port, user, password | env file | `FT_MQTT_HOST`, `FT_MQTT_PORT`, `FT_MQTT_USER`, `FT_MQTT_PASSWORD` |
| AI service URL and token | env file | `FT_AI_URL`, `FT_AI_TOKEN` |
| Token expiry, timeouts, limits | env file or settings table | `FT_ACCESS_TOKEN_MINUTES`, `FT_CMD_TIMEOUT_S`, `FT_HEARTBEAT_TIMEOUT_S` |
| Frontend API and WebSocket base URLs | Next.js public env file | `NEXT_PUBLIC_API_BASE`, `NEXT_PUBLIC_WS_URL` |

Rules: the env file is in `.gitignore`. Thresholds that an operator edits at runtime live in the database (NFR-MAINT-04), not in code.

## 12. Testability

| Aid | Purpose |
|---|---|
| C-SIM simulator | Replaces the rover for all PH-05..PH-10 tests |
| Fault injection in simulator | Obstacle, low battery, low tank, missing heartbeat (FR-M18-04) |
| Service interfaces | Services can be tested without MQTT or HTTP |
| Health endpoint | Reports database, broker and AI availability (FR-M18-03) |

## 13. Open items

| Ref | Item |
|---|---|
| DEC-002 | Training framework (affects C-AISERV model wrappers) |
| ADR-001 | SQLite only (closed DEC-004): C-DB and all repositories use SQLite; schema changes use tracked migrations |
| DEC-006 | WebSocket method |
| DEC-008 | Frontend serving |
| DEC-009 | AI inference location |
| OQ-003 | Soil fields for C-FERT |

## 14. Traceability

| FR / NFR | Component |
|---|---|
| FR-M03-04, FR-M12-07 | C-WS |
| FR-M06-02, FR-M06-03 | C-CMD |
| FR-M08-03, FR-M08-06, FR-M17-02 | C-SAFE |
| FR-M08-01, FR-M08-05 | C-IRR |
| FR-M13-01..06 | C-ALERT |
| FR-M12-01..06 | C-MQTT, C-INGEST |
| FR-M19-01..06, FR-M20-01..06, FR-M21-01..06, FR-M22-01..06 | C-AIREST, C-AISERV, C-FERT, C-KB |
| NFR-MAINT-02 | Module folder map, Section 5 |
| NFR-REL-04 | C-SAFE second layer |
