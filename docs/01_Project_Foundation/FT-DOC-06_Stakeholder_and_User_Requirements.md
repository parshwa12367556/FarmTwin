# FT-DOC-06 – Stakeholder and User Requirements

| Field | Value |
|---|---|
| Document ID | FT-DOC-06 |
| Title | Stakeholder and User Requirements |
| Version | 0.1.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (Batch 1) |

## 1. Purpose

This document identifies who uses and reviews FarmTwin, the roles in the system, and the stakeholder requirements. Each requirement links to an objective in FT-DOC-03. No interviews or field surveys have been held, so requirements come from the project brief and reasonable use analysis. They are `Proposed design` until the project owner approves them.

## 2. Stakeholder register

| ID | Stakeholder | Role in project | Interest | Influence |
|---|---|---|---|---|
| STK-01 | Project owner / individual developer | Builds, tests and documents the system | Complete, safe, demonstrable project | High |
| STK-02 | Farmer / farm operator | Uses the rover and dashboard | Time savings, water savings, clear advice | High |
| STK-03 | Academic guide / evaluator | Reviews design, evidence and results | Traceability, honesty, technical depth | High |
| STK-04 | Agronomy advisor / teacher | Checks advisory logic and AI limits | Safe, sourced advice and clear limits | Medium |
| STK-05 | Demo audience / hackathon judges | Watches the live demonstration | Clear live view and working safe behaviour | Medium |
| STK-06 | Future maintainer | Takes over the code and documents | Readable code and documentation | Low |

## 3. System user roles

| Role | Access | Capabilities |
|---|---|---|
| Administrator | Full | Manage users, devices, settings, view all data |
| Operator | Standard | View monitoring, send movement and pump commands, upload images |
| Viewer | Read-only | View dashboard, maps, Digital Twin, history, AI results |
| Device | Machine account | Publish telemetry, receive commands, send ACK (MQTT credentials) |
| Service | Internal | AI inference service, simulator |

Role and authentication details are in FT-DOC-45 (Batch 7). The final role model depends on DEC-007.

## 4. Stakeholder context diagram

```mermaid
flowchart LR
    OP["STK-02 Farmer / Operator"] -->|uses| DB["FarmTwin Dashboard"]
    AD["Administrator"] -->|configures| DB
    VW["STK-04 Agronomy Advisor"] -->|uploads photos, reviews advice| DB
    DB -->|live data and control| RV["FarmTwin Rover (ESP32)"]
    RV -->|telemetry| BK["Backend: FastAPI + SQLite + MQTT"]
    BK -->|live updates| DB
    BK -->|AI requests| AI["AI Services"]
    AI -->|results with confidence| BK
    EV["STK-03 Evaluator"] -->|reviews evidence| DOC["Documentation and Test Evidence"]
    AU["STK-05 Demo Audience"] -->|observes| DB
```

Figure FT-DOC-06-1: Stakeholder context of FarmTwin.

## 5. Stakeholder requirements

Priority uses MoSCoW. `Test ref` points to a test case group that will be defined in Batch 7.

| ID | Stakeholder | Requirement | Priority | Links to | Test ref | Label |
|---|---|---|---|---|---|---|
| SR-01 | STK-02 | The system must show current soil moisture, soil pH, air temperature, humidity and rain status for the selected device. | Must | OBJ-01, OBJ-02 | TC-DASH | Proposed design |
| SR-02 | STK-02 | The system must show water tank level, flow state and whether the pump is on. | Must | OBJ-05 | TC-IRR | Proposed design |
| SR-03 | STK-02 | The user must be able to start and stop rover movement and the pump, and must see whether each command was acknowledged. | Must | OBJ-03, OBJ-05 | TC-CTRL | Proposed design |
| SR-04 | STK-02 | Movement must stop when an obstacle is detected or when the control link is lost. | Must | OBJ-03 | TC-SAFE | Approved baseline |
| SR-05 | STK-02 | A physical emergency stop must remove actuator power and must not auto-resume. | Must | OBJ-03 | TC-SAFE | Approved baseline |
| SR-06 | STK-02 | The user must see battery level and solar charge state, and get a low-battery alert. | Must | OBJ-06 | TC-PWR | Proposed design |
| SR-07 | STK-02 | The user must see the rover position and track on a map, with accuracy shown. | Should | OBJ-04 | TC-GPS | Proposed design |
| SR-08 | STK-02 | The user must see a live 3D model of the rover that matches its state. | Should | OBJ-07 | TC-TWIN | Approved baseline |
| SR-09 | STK-02 | The user must upload a crop photo and receive a disease result with confidence, or an abstain message. | Must | OBJ-08 | TC-AI | Approved baseline |
| SR-10 | STK-02 | The user must upload a photo for pest detection and receive detections with confidence, or an abstain message. | Should | OBJ-09 | TC-AI | Approved baseline |
| SR-11 | STK-02 | The user must receive nutrient deficiency screening from an image with confidence. | Should | OBJ-10 | TC-AI | Approved baseline |
| SR-12 | STK-02 | The user must enter soil test data, crop and growth stage to get a fertilizer recommendation, and crop name alone must not be accepted. | Must | OBJ-11 | TC-AI | Approved baseline |
| SR-13 | STK-02 | The user must receive pest and disease management advice that shows its verified source. | Should | OBJ-12 | TC-ADV | Approved baseline |
| SR-14 | STK-04 | The system must never label an AI result as a confirmed agronomic diagnosis. | Must | OBJ-08, OBJ-12 | TC-AI | Approved baseline |
| SR-15 | STK-04 | The system must not give a pesticide dose or product prescription from image input alone. | Must | OBJ-12 | TC-ADV | Approved baseline |
| SR-16 | STK-02 | The system must record history and allow export of records. | Should | OBJ-13 | TC-REP | Proposed design |
| SR-17 | STK-02 | The dashboard must work on desktop and mobile screen sizes. | Should | OBJ-07 | TC-UI | Proposed design |
| SR-18 | STK-03 | Every requirement must be traceable to a module, a phase and a test. | Must | OBJ-14 | Doc review | Approved baseline |
| SR-19 | STK-03 | The system must clearly show whether data is measured or simulated, and whether a command is sent, acknowledged or failed. | Must | OBJ-13 | TC-TWIN, TC-CTRL | Proposed design |
| SR-20 | STK-01 | The system must run on the developer laptop within 8 GB RAM without paid services. | Must | OBJ-14 | TC-DEPLOY | Approved baseline |
| SR-21 | STK-01 | The system must keep the simulator and real firmware on the same message schema. | Must | OBJ-13 | TC-MQTT | Proposed design |
| SR-22 | STK-01 | The system must log safety events (E-stop, obstacle stop, timeout stop, low battery) with time and device. | Must | OBJ-03, OBJ-06 | TC-SAFE | Proposed baseline |
| SR-23 | STK-05 | The demo must show live telemetry, a safe stop and a Digital Twin update in one flow. | Should | OBJ-07 | TC-DEMO | Proposed design |
| SR-24 | STK-06 | Code and documents must use the naming and ID rules in FT-PM-02. | Could | OBJ-14 | Doc review | Approved baseline |

## 6. User interaction summary

| User action | Expected response | Module |
|---|---|---|
| Log in | Role-based view opens | M01 |
| Select a device | Dashboard shows its latest state | M02, M03 |
| Send "move forward" | Command state changes to sent, then acknowledged or failed | M06, M12 |
| Press stop | All movement commands stop | M17 |
| Set moisture thresholds | New rule saved and applied to next telemetry | M08, M16 |
| Switch pump on | Pump starts only if interlocks pass | M08, M09 |
| Upload a leaf photo | Result with confidence, or abstain | M19, M21 |
| Enter soil test values | Fertilizer recommendation with rule reference | M21 |
| Open advisory | Advice text with source reference | M22 |
| Open history | Charts for selected range | M14 |
| Export data | CSV or report file | M15 |

## 7. Conflicts and trade-offs

| Conflict | Resolution |
|---|---|
| Simple one-screen dashboard vs many modules | Main dashboard shows key live state; other modules open in panels or tabs. |
| AI usefulness vs safety | AI shows confidence and abstain; advisory is sourced text only. |
| Low cost vs sensor accuracy | Low-cost sensors with calibration records and displayed data quality. |
| One developer vs 22 modules | Phase order delivers testable pieces; optional features can be dropped first. |
| Fully offline demo vs cloud AI | Local inference first (DEC-009); offline tile plan (ASM-015). |

## 8. Validation plan

Interviews with a farmer or agronomy teacher are **not done**. To validate these requirements:

1. Project owner reviews and approves this list (start of Batch 2).
2. If a farmer or teacher is available, run a short review of SR items and record changes in the revision history.
3. Map every SR to FR/NFR items in FT-DOC-07 (Batch 2).

## 9. Open items

| Ref | Item |
|---|---|
| DEC-007 | Final role model |
| OQ-008 | Regional language labels |
| OQ-011 | Number of users and roles for the demo |
