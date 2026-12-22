# Architecture Diagrams

| Field | Value |
|---|---|
| Document ID | PLAN-ARCH-10 |
| Title | Architecture Diagrams |
| Version | 0.3.0 |
| Status | Draft – for review |
| Date | 2026-12-22 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-09..20, diagrams/README.md (DEC-014) |
| 0.3.0 | 2026-12-22 | Developer | Expanded to full Batch 3 document: corrected source count to 40 and added Digital Twin row; added 3 new Batch 3 architecture diagrams; added diagram purpose, trust-boundary notes, category coverage and rules |

## 1. Purpose

This document is the index and guide for architecture diagram sources. Diagrams use Mermaid. Source files live in `docs/diagrams/` and each source is listed in `docs/diagrams/README.md` with its figure caption and the document that cites it.

Diagram sources are not rendered by a Mermaid tool yet. Rendering and validation of all sources is part of the Batch 3 diagram step (Step 7). No diagram is `Tested` until a render check passes.

## 2. Scope

In scope: existing diagram sources, new Batch 3 architecture diagram sources, diagram categories required by Batch 3, diagram rules, trust boundaries and cross-references.

Out of scope: creating all missing UML categories (class, state, conceptual ERD) — those are Batch 3 Step 7 work in `docs/diagrams/`; detailed hardware wiring (Batch 5); Digital Twin and AI model detail (Batch 6).

## 3. Design overview

### 3.1 Diagram rules

1. File name: `<DocID>_Fig-<n>.mmd` (for example `PLAN-ARCH-02_Fig-1.mmd`).
2. Source text in `docs/diagrams/` is the master; the document copy must match. Edit both in the same change.
3. Mermaid types: `flowchart`, `sequenceDiagram`, `erDiagram`, `classDiagram`, `stateDiagram-v2`.
4. Every diagram has a caption: `Figure <DocID>-<n>: <title>` and states the source path.
5. Every diagram must match the written text and the approved architecture.
6. Do not show unvalidated wiring as final. Hardware is provisional.
7. Show module and component IDs (`Mxx`, `C-*`) consistently.
8. Do not invent components or hardware capabilities.

### 3.2 Existing source diagrams (40)

| Group | Sources | Files | Purpose | Trust boundary shown |
|---|---|---|---|---|
| Stakeholder context | `FT-DOC-06_Stakeholder_Context.mmd` | 1 | Actors and the dashboard | Not applicable (context) |
| System context | `FT-DOC-09_Fig-1.mmd` | 1 | Users, dashboard, backend, broker, device, simulator, AI, database | TB-01, TB-03, TB-04, TB-05 |
| Hardware blocks | `FT-DOC-10_Fig-1..2.mmd` | 2 | Rover hardware blocks and provisional power tree | TB-05 |
| Backend components | `FT-DOC-11_Fig-1.mmd` | 1 | Backend services, AI bridge, MQTT, WebSocket, database | TB-02, TB-03, TB-04 |
| IoT communication | `FT-DOC-12_Fig-1..3.mmd` | 3 | Communication topology, telemetry path, command/ACK path | TB-04, TB-05 |
| Data flows | `FT-DOC-15_Fig-1..6.mmd` | 6 | Context, Level 1, P3 ingest, P4 command/safety, P5 irrigation, P8 AI | TB-01..TB-05 |
| Use cases | `FT-DOC-16_Fig-1.mmd` | 1 | Actor use cases M01–M22 | TB-01 |
| Activities | `FT-DOC-17_Fig-1..7.mmd` | 7 | Login, telemetry ingest, movement command, automatic irrigation, AI screening, fertilizer, E-stop | TB-01..TB-05 |
| Sequences | `FT-DOC-18_Fig-1..9.mmd` | 9 | Login, telemetry, command/ACK, obstacle stop, irrigation, disease screening, fertilizer/advisory, E-stop/reset, device offline | TB-01..TB-05 |
| Component diagram | `FT-DOC-19_Fig-1.mmd` | 1 | Backend, AI and presentation components | TB-01..TB-04 |
| Deployment | `FT-DOC-20_Fig-1.mmd` | 1 | Development laptop processes and ports | TB-01..TB-05 |
| Security | `SEC-BASE`, `SEC-TM`, `SEC-ARCH`, `SEC-AUTH`, `SEC-IOT`, `SEC-IR` | 6 | Security lifecycle, trust boundaries, security layers, login and lockout, MQTT auth/ACL, incident response | TB-01..TB-06 |
| Digital Twin sync | `digital_twin/PLAN-TW-05_Fig-1.mmd` | 1 | Real-time state synchronisation to the Twin | TB-01, TB-04 |
| **Total** | | **40** | | |

### 3.3 New Batch 3 architecture source diagrams (3)

| File | Figure | Used in | Purpose | Trust boundary shown |
|---|---|---|---|---|
| `PLAN-ARCH-02_Fig-1.mmd` | PLAN-ARCH-02-1 | `02_High_Level_Architecture.md` | Zones and all 15 logical components with connections | TB-01..TB-06 |
| `PLAN-ARCH-03_Fig-1.mmd` | PLAN-ARCH-03-1 | `03_Low_Level_Architecture.md` | Backend internal layers and dependency direction | TB-02, TB-03, TB-04 |
| `PLAN-ARCH-07_Fig-1.mmd` | PLAN-ARCH-07-1 | `07_Data_Flow_Architecture.md` | End-to-end data flow with data classes | TB-01..TB-05 |

Current `.mmd` source count: 43 (40 existing + 3 new). All 43 are in `docs/diagrams/` and listed in `docs/diagrams/README.md`.

### 3.4 Coverage against the 20 required Batch 3 diagram categories

| # | Category | Coverage | Status |
|---|---|---|---|
| 1 | System architecture diagrams | FT-DOC-09-1, PLAN-ARCH-02-1, FT-DOC-19-1 | Present (draft) |
| 2 | High-level architecture diagram | PLAN-ARCH-02-1 | Present (draft) |
| 3 | Low-level component diagrams | PLAN-ARCH-03-1, FT-DOC-19-1 | Present (draft) |
| 4 | Use case diagrams | FT-DOC-16-1 | Present (draft) |
| 5 | Activity diagrams | FT-DOC-17-1..7 | Present (draft); GPS, power, reports, settings not shown |
| 6 | Sequence diagrams | FT-DOC-18-1..9 | Present (draft); GPS and status pages not shown |
| 7 | Class diagrams | None | Missing — Step 7 |
| 8 | State diagrams | None | Missing — Step 7 |
| 9 | Entity relationship diagrams | None in `docs/diagrams/` | Missing — Step 7 (conceptual only; schema is Batch 4) |
| 10 | Data flow diagrams | FT-DOC-15-1..6, PLAN-ARCH-07-1 | Present (draft) |
| 11 | Deployment diagrams | FT-DOC-20-1 | Present (draft); production view is a table in ARCH-09, not an approved diagram |
| 12 | MQTT communication diagrams | FT-DOC-12-1..3 | Present (draft) |
| 13 | Authentication flow diagrams | FT-DOC-17-1, FT-DOC-18-1, SEC-AUTH-1 | Present (draft) |
| 14 | Robot control flow diagrams | FT-DOC-15-4, FT-DOC-17-3, FT-DOC-18-3 | Present (draft) |
| 15 | Sensor telemetry flow diagrams | FT-DOC-15-3, FT-DOC-17-2, FT-DOC-18-2, FT-DOC-18-4, PLAN-ARCH-07-1 | Present (draft) |
| 16 | Irrigation workflow diagrams | FT-DOC-15-5, FT-DOC-17-4, FT-DOC-18-5 | Present (draft) |
| 17 | Digital Twin synchronization diagrams | `digital_twin/PLAN-TW-05_Fig-1.mmd` | Present; moved into index |
| 18 | AI/ML pipeline diagrams | FT-DOC-15-6, FT-DOC-17-5, FT-DOC-17-6, FT-DOC-18-6, FT-DOC-18-7 | Present (draft); training pipeline not shown — Step 7 |
| 19 | Fault and emergency-stop flow diagrams | FT-DOC-17-7, FT-DOC-18-8, SEC-IR-1 | Present (draft) |
| 20 | Security trust-boundary diagrams | SEC-TM-1, SEC-ARCH-1, SEC-BASE-1, SEC-IOT-1 | Present (draft) |

### 3.5 Diagram organisation

The 12 category subfolders exist with `.gitkeep` files (`system_architecture`, `use_case`, `data_flow`, `database_erd`, `api_sequence`, `mqtt_communication`, `hardware_circuit`, `firmware_flow`, `digital_twin`, `ai_ml_pipeline`, `security_threat_model`, `deployment`). Only `digital_twin/` is used. The existing sources stay at the flat path `docs/diagrams/` to avoid breaking citations; the move to subfolders is awaiting the diagram path rule decision in the Batch 3 review gate (G1). New sources added in Batch 3 also use the flat path with the `PLAN-<AREA>_Fig-<n>.mmd` pattern until that rule is decided.

## 4. Component responsibilities

| Item | Responsibility |
|---|---|
| Diagram source files | Single master text for each diagram |
| `docs/diagrams/README.md` | Index of every source file, caption and using document |
| `10_Architecture_Diagrams.md` | Architecture diagram overview, rules, coverage and trust boundaries |
| Source documents (FT-DOC-09..20, SEC files) | Inline diagrams and captions for the original set |
| Batch 3 architecture documents | Inline diagram references and captions for new diagrams |

## 5. Technical decisions

| Decision | Choice | Status |
|---|---|---|
| Diagram language | Mermaid | Proposed design |
| Source location | Flat `docs/diagrams/` until path rule is decided | Pending decision (G1) |
| Existing sources | Not edited in this step; reused as cited | Proposed design |
| New architecture diagrams | 3 sources added with captions and README rows | Proposed design |
| Rendering tool | Mermaid renderer not selected yet; validation pending | Pending decision (Step 7) |
| Missing categories | Class, state, conceptual ERD and missing workflow diagrams created in Step 7 | Not started |
| Legacy source files | FT-DOC / SEC documents and diagrams remain as reference | Approved baseline (DEC-014) |

## 6. Dependencies

| Item | Depends on |
|---|---|
| Diagram index | `docs/diagrams/README.md`, source file names |
| Inline diagrams | Source file text must stay identical to the document copy |
| Model of the architecture | `01_System_Architecture_Overview.md` to `09_Deployment_Architecture.md` |
| Trust boundaries | `docs/15_Security_and_Privacy/04_THREAT_MODEL.md` |
| Missing diagram creation | Architecture text (Batch 3 Step 5), UI/UX labels (Step 6), directory/path rule (G1), Mermaid renderer |
| Validation | Mermaid renderer availability on the laptop |

## 7. Interfaces

| Diagram type | Main input | Main consumer |
|---|---|---|
| Flowcharts (HLD, LLD, data flow, use case, activity, deployment, security) | Architecture components, layers, rules | Reviewers, Batch 4–8 design teams |
| Sequence diagrams (FT-DOC-12, FT-DOC-18, section flows) | Runtime order and ACK/timeout behaviour | Test design (Batch 7) and implementation (Batch 4+) |
| State diagrams (Step 7) | Command and device state machines | `C-CMD`, `C-FW` design |
| Class diagrams (Step 7) | Service, domain and model structure | Backend implementation |
| ER diagrams (Step 7, conceptual) | Data entity groups from ADR-001 and Batch 4 plan | Database design (Batch 4) |

## 8. Data flow

Diagrams show these data flows, consistent with `07_Data_Flow_Architecture.md`:

1. Telemetry from device/simulator to dashboard and Twin (FT-DOC-12-2, FT-DOC-18-2, PLAN-ARCH-07-1).
2. Command from dashboard through backend safety and MQTT to device and ACK back (FT-DOC-12-3, FT-DOC-18-3).
3. Automatic irrigation decision and pump command (FT-DOC-15-5, FT-DOC-17-4, FT-DOC-18-5).
4. Safety stop and E-stop chain (FT-DOC-17-7, FT-DOC-18-8).
5. AI inputs to results and advisory (FT-DOC-15-6, FT-DOC-17-5, FT-DOC-17-6, FT-DOC-18-6, FT-DOC-18-7).

## 9. Security considerations

1. Trust boundaries TB-01..TB-06 are taken from the threat model. Each diagram that crosses a boundary marks the crossing where practical.
2. Security diagrams: SEC-TM-1 (boundaries), SEC-ARCH-1 (security layers), SEC-AUTH-1 (login and lockout), SEC-IOT-1 (MQTT auth/ACL), SEC-IR-1 (incident response).
3. Diagrams must not show a direct path from browser to SQLite, from AI service to SQLite, or from AI service to an actuator.
4. Diagrams must not show the simulator sharing a device ID, credential or topic with the rover.
5. No control is `Implemented` or `Verified`. Baseline SEC-001..SEC-300 mapping is pending (BLK-01).

## 10. Error and failure handling

| Failure | Handling |
|---|---|
| Diagram source and document copy differ | Treat the source as master; update the document in the same change; add the mismatch to the consistency report |
| Mermaid render error | Do not mark the diagram valid; fix the syntax and re-render |
| Diagram contradicts architecture text | Fix the text or diagram in one change; record the correction |
| Missing diagram category | Listed in Section 3.4; create in Step 7; do not claim coverage before the source exists |
| Wrong count in index | Correct the count against the file system and `diagrams/README.md` (this fix: 39 → 40, now 43) |
| Stale path after move | Update every citing document and README in the same change |

## 11. Limitations

1. No diagram has been rendered or visually checked yet. Diagram syntax validity is `NOT VERIFIED`.
2. Class, state and conceptual ERD diagrams do not exist yet.
3. Some workflows required by the 22 modules are not yet drawn (GPS, battery/solar, reports, settings, AI training pipeline).
4. Path organisation is flat until the path rule decision.
5. Hardware diagrams are provisional; they must not be treated as final wiring.
6. Diagram rendering on the laptop may need a local Mermaid tool; no online renderer is used (offline demo rule).

## 12. Design assumptions

| Assumption | Basis |
|---|---|
| Mermaid is an acceptable diagram language | FT-PM-02, Section 10 |
| Existing FT-DOC/SEC diagram files remain valid reference | DEC-014 |
| Hardware and Digital Twin/AI diagram detail comes later | Batch 5/6; DEC-001 pending |
| A Mermaid renderer can be run locally for validation | Offline demo rule; `To be verified` |

## 13. Acceptance criteria

| ID | Criterion | Verification |
|---|---|---|
| AC-DGM-01 | Source count and table match the file system and `diagrams/README.md` | Count check |
| AC-DGM-02 | Every new diagram has a caption, source path, purpose and trust-boundary note | Document review |
| AC-DGM-03 | Every diagram is consistent with architecture text and component IDs | Consistency review (Step 9) |
| AC-DGM-04 | All 20 required categories have at least one source, or a recorded gap | Coverage table review after Step 7 |
| AC-DGM-05 | Every Mermaid source renders without error | Render check evidence (Step 7) |
| AC-DGM-06 | No diagram shows forbidden paths (browser → SQLite, AI → SQLite, AI → actuator) | Architecture review |

## 14. References

| Reference | Path |
|---|---|
| Diagram source index | `docs/diagrams/README.md` |
| System architecture overview | `02_System_Architecture/01_System_Architecture_Overview.md` |
| High-level architecture | `02_System_Architecture/02_High_Level_Architecture.md` |
| Low-level architecture | `02_System_Architecture/03_Low_Level_Architecture.md` |
| Component architecture | `02_System_Architecture/06_Component_Architecture.md` |
| Data flow architecture | `02_System_Architecture/07_Data_Flow_Architecture.md` |
| Communication architecture | `02_System_Architecture/08_Communication_Architecture.md` |
| Deployment architecture | `02_System_Architecture/09_Deployment_Architecture.md` |
| Source architecture documents | `docs/03_System_Architecture/FT-DOC-09..12, 15..20` |
| Threat model | `docs/15_Security_and_Privacy/04_THREAT_MODEL.md` |
| Security architecture | `docs/15_Security_and_Privacy/05_SECURITY_ARCHITECTURE.md` |
| Batch 3 review report | `docs/00_Project_Management/12_Batch_3_Review_Report.md` |

## 15. Status

`Draft – for review`. Diagram rendering is `NOT VERIFIED`. No part is `Implemented` or `Tested`.
