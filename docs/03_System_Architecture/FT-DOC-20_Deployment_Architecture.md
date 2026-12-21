# FT-DOC-20 – Deployment Architecture

| Field | Value |
|---|---|
| Document ID | FT-DOC-20 |
| Title | Deployment Architecture |
| Version | 0.3.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (Batch 3) |
| 0.2.0 | 2026-12-21 | Developer | Recorded ADR-001: SQLite in every environment; closed DEC-004 |
| 0.3.0 | 2026-12-21 | Developer | Added Next.js frontend process, port and start step per ADR-001 (DEC-008 pending) |

## 1. Purpose

This document describes where each FarmTwin part runs, in which environments, with which ports and in which start order. It covers the development laptop first, because that is the only environment available now. Hardware deployment is planned but not yet built. Installation steps are in FT-DOC-66 (Batch 8).

## 2. Environments

| ID | Environment | Where | Purpose | Status |
|---|---|---|---|---|
| ENV-01 | Development | Windows laptop, 8 GB RAM | Build and test the full flow with the simulator | Proposed design |
| ENV-02 | Training | Google Colab | Dataset checks and model training | Approved baseline |
| ENV-03 | Demo (offline) | Laptop, no internet, simulator or rover over local Wi-Fi or hotspot | Final demonstration | Proposed design |
| ENV-04 | Hardware test | Laptop + rover + WiFi/hotspot | PH-13 and PH-14 hardware testing | Proposed design |
| ENV-05 | Cloud (optional) | Remote host | Only if local needs exceed the laptop | Pending decision (DEC-003, DEC-009) |

ADR-001 applies to every environment: SQLite is the only database in ENV-01 to ENV-05. Large files (AI images, model artifacts) may live in protected folders; their metadata and references stay in SQLite.

## 3. Development deployment diagram

```mermaid
flowchart LR
    subgraph LAPTOP["Windows laptop (8 GB RAM)"]
        subgraph BROWSER["Browser (Chrome or Edge)"]
            WEB["Rendered dashboard: C-WEB, C-DT, C-MAP, C-CH"]
        end
        WEBAPP["Process: Next.js frontend (port 3000, or static export served by FastAPI per DEC-008)"]
        subgraph API_PROC["Process: farmtwin-api (Python, port 8000)"]
            API["FastAPI app"]
            MQ["Paho MQTT client thread"]
            WSP["WebSocket manager"]
        end
        subgraph AI_PROC["Process: farmtwin-ai (Python, port 8001)"]
            AIS["FastAPI app + model files + KB"]
        end
        BRK["Process: mosquitto (port 1883, localhost)"]
        DBF[("FarmTwin.db (SQLite file)")]
        SIM["Process: simulator/sim_device.py"]
        ENVF[".env (not committed)"]
    end
    WEB <-->|HTTP :3000 or :8000| WEBAPP
    WEBAPP <-->|HTTP :8000, WS :8000/ws| API
    API <-->|localhost:8001 HTTP| AIS
    API <-->|localhost:1883 MQTT| BRK
    SIM <-->|MQTT| BRK
    API --> DBF
    API --- ENVF
    AIS --- ENVF
    subgraph COLAB["Google Colab (offline step)"]
        NB["Training notebooks"]
    end
    NB -. export model file by manual download .-> AIS
```

Figure FT-DOC-20-1: Development deployment. Source: `diagrams/FT-DOC-20_Fig-1.mmd`.

## 4. Processes and ports

| Process | Port | Bind | Depends on | Purpose |
|---|---|---|---|---|
| Mosquitto (`mosquitto`) | 1883 | localhost now; LAN with auth for hardware tests | Config file, password file | MQTT broker |
| Backend (`farmtwin-api`) | 8000 | localhost or LAN for a phone on the same network | Mosquitto, SQLite (`FarmTwin.db`), AI service for AI routes | REST API, WebSocket, MQTT client |
| Frontend (Next.js) | 3000 proposed (or 8000 as static export) | localhost | Backend for REST and WebSocket | Next.js, React, TypeScript app; serving method is DEC-008 |
| AI service (`farmtwin-ai`) | 8001 | localhost only | Model files, KB files | Inference, fertilizer rules, advisory |
| Simulator (`sim_device.py`) | — | outbound only | Mosquitto | Simulated telemetry and ACK |
| Browser | — | — | Backend | Dashboard, Twin, map, charts |
| ESP32 firmware | — | outbound only | Wi-Fi/hotspot, Mosquitto (PH-13) | Field device |

No port is exposed to the internet. Any LAN exposure during hardware tests needs authentication on the broker and the API.

## 5. Configuration variables (names only)

Values are never written in documents or committed. The file is `.env` in `backend/` and `ai_service/`.

| Variable | Used by | Purpose |
|---|---|---|
| `FT_DB_URL` | Backend | SQLite file path |
| `FT_SECRET_KEY` | Backend | Token signing |
| `FT_ACCESS_TOKEN_MINUTES` | Backend | Token lifetime |
| `FT_MQTT_HOST`, `FT_MQTT_PORT` | Backend | Broker address |
| `FT_MQTT_USER`, `FT_MQTT_PASSWORD` | Backend | Backend broker account |
| `FT_AI_URL`, `FT_AI_TOKEN` | Backend | AI service address and token |
| `FT_CMD_TIMEOUT_S`, `FT_HEARTBEAT_TIMEOUT_S` | Backend | Timeouts (may move to settings table) |
| `FT_MODEL_DIR` | AI service | Model file folder |
| `FT_KB_DIR` | AI service | Advisory knowledge base folder |
| `NEXT_PUBLIC_API_BASE`, `NEXT_PUBLIC_WS_URL` | Frontend | Backend REST and WebSocket addresses at build time |

Device secrets for the rover and simulator are stored in the devices table (hashed or protected) and in the broker password file. They are not in source control.

## 6. Start order (development and demo)

1. Mosquitto broker.
2. Backend `farmtwin-api` (connects to broker, runs SQLite migrations on `FarmTwin.db`, starts WebSocket).
3. AI service `farmtwin-ai` (loads model files and KB).
4. Frontend: build with Next.js and serve it per DEC-008 (static export through FastAPI, or `next start` on port 3000).
5. Browser opens the dashboard (on port 8000 or 3000, per DEC-008).
6. Simulator starts (or the rover powers on in ENV-04).
7. Check `GET /health`: database, broker and AI service must report up (FR-M18-03).

Stop order: simulator or rover first, then AI service, then backend, then broker. Stopping the backend does not stop the rover: firmware interlocks keep the rover safe on link loss (FR-M17-04).

## 7. Training environment (Colab)

| Step | Action | Output |
|---|---|---|
| 1 | Prepare and upload a dataset copy per FT-DOC-36..38 | Dataset in Colab session |
| 2 | Run training notebook per FT-DOC-39 | Metrics and model file |
| 3 | Record metrics per FT-DOC-40 | Evaluation record |
| 4 | Download model file and metadata | File copied to `ai_service` model folder (manually) |
| 5 | Register model name and version | Entry in the model registry (C-MODELS) |

Colab is an offline step. No runtime request from the demo depends on Colab or the internet.

## 8. Hardware test deployment

| Item | Plan | Status |
|---|---|---|
| Network | Laptop hotspot or local Wi-Fi; broker reachable with authentication | To be verified |
| Rover | ESP32 with firmware from PH-13, device ID and secret registered in the dashboard | To be verified |
| Power | Battery charged; emergency stop tested before first motor test | Approved baseline |
| Site | Open area, clean water for pump tests, safe distance during motor tests | Approved baseline |
| Fallback | Simulator stays available if the rover fails | Proposed design |

## 9. Offline demo requirements

1. Map tiles are cached locally for the demo area (NFR-REL-06, ASM-015).
2. AI inference runs locally (DEC-009).
3. No CDN is used: Next.js, React, Chart.js, Three.js and Leaflet are bundled from local npm packages; CSS and fonts are local.
4. Fonts and icons are local.
5. A pre-loaded history dataset is available if telemetry fails.

## 10. Update and rollback

| Item | Method | Rollback |
|---|---|---|
| Backend or AI code | Replace files and restart the process | Keep the previous version folder or git commit |
| Frontend | Rebuild Next.js app from a known commit and restart or redeploy the export | Re-serve the previous build |
| Database schema | Tracked migrations (NFR-COMP-04) | Restore the database file copy taken before migration |
| Model version | Copy new file and register a new version; switch the active version | Switch back to the previous version |
| Knowledge base | Versioned folder; new version activated after check | Keep previous folder |
| Firmware | USB cable re-flash during development (no OTA in scope, EXC-13) | Re-flash previous build |

## 11. Security notes for deployment

- Bind the AI service and, in development, the broker to localhost.
- Backend access over LAN needs authentication and strong tokens.
- Firewall rule allows only the ports in Section 4 on the local network.
- Default passwords are never used for the broker, dashboard or device accounts.
- The `.env` file is ignored by git; secrets are not in `README.md` or documents.

## 12. Traceability

| Requirement | Where addressed |
|---|---|
| NFR-COMP-01 | Section 2, ENV-01 |
| NFR-REL-06 | Section 9 |
| NFR-SEC-06 | Sections 5, 11 |
| FR-M18-03 | Section 6, health check |
| OBJ-14, SR-20 | Sections 2–11 |
| Phase PH-13, PH-14 | Sections 7, 8 |

## 13. Open items

| Ref | Item |
|---|---|
| DEC-003 | Broker host |
| DEC-006 | WebSocket method |
| DEC-008 | Frontend serving |
| DEC-009 | AI inference location |
| OQ-007 | Emergency stop before first rover power-up |
| FT-DOC-66 | Step-by-step installation guide (Batch 8) |
