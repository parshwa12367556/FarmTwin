# Batch 3 Review Report

| Field | Value |
|---|---|
| Document ID | PLAN-PM-12 |
| Title | Batch 3 Review Report – System Architecture, UI/UX and UML |
| Version | 0.1.0 |
| Status | Draft – for review (review gate G1) |
| Date | 2026-12-22 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover, Batch 3 |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-22 | Developer | Initial Batch 3 review report (Step 1) |

## 1. Purpose and scope

This report is Deliverable 1 of Batch 3. It records the state of the existing FarmTwin documentation before Batch 3 writing starts. It covers:

- Existing document and diagram inventory.
- Completion status of every Batch 3 document and diagram.
- Missing information, inconsistencies and conflicts.
- Unresolved architecture decisions.
- Required corrections and the proposed execution sequence.

No existing document was modified for this report. No Batch 4 work, no code and no implementation claim is included. Nothing in this report changes an approved baseline.

## 2. Method

The review inspected these areas:

1. `docs/00_Project_Management/` (FT-PM-01..05, numbered management files).
2. Approved Batch 1 documents (`01_Project_Foundation/FT-DOC-01..06`).
3. Approved Batch 2 documents (`02_Requirements/FT-DOC-07`, `FT-DOC-08`).
4. Batch 3 source documents (`03_System_Architecture/FT-DOC-09..12, 15..20`, `ADR-001`).
5. Batch 3 working documents (`02_System_Architecture/`, `03_UI_UX_Design/`).
6. All diagram sources in `docs/diagrams/`.
7. Related security files in `15_Security_and_Privacy/`.

Checks run: file inventory, line counts, section headings, diagram type counts, figure captions, and keyword search for conflicting technology names (`MongoDB`, `PostgreSQL`, `MySQL`, `Redis`, `HTML/CSS/JS`, `GraphQL`, `Socket.IO`).

## 3. Existing document inventory

### 3.1 Batch 1 – Project foundation and management (index state: Approved 2026-12-21)

| Document | File | State at index |
|---|---|---|
| FT-PM-01..05 | `00_Project_Management/FT-PM-0x_*.md` | Created |
| FT-DOC-01..06 | `01_Project_Foundation/FT-DOC-0x_*.md` | Created |
| Security set (23 files) | `15_Security_and_Privacy/` | Created; files 01 and 03 are placeholders (BLK-01); 16, 17, 20, 21, 22 are templates with no results |

### 3.2 Batch 2 – Requirements and scope (index state: Approved 2026-12-21)

| Document | File | Header status |
|---|---|---|
| FT-DOC-07 | `02_Requirements/FT-DOC-07_Requirements_Specification.md` | Draft – for review |
| FT-DOC-08 | `01_Project_Foundation/FT-DOC-08_Scope_Exclusions_and_Assumptions.md` | Not changed in Batch 3 |

### 3.3 Batch 3 source set (authoritative FT-DOC set for Batch 3)

| Document | File | Header status | Version |
|---|---|---|---|
| FT-DOC-09 | `03_System_Architecture/FT-DOC-09_System_Architecture_Document.md` | Draft – for review | 0.3.0 |
| FT-DOC-10 | `05_Hardware_Design/FT-DOC-10_Hardware_Architecture_Document.md` | Draft – for review | — |
| FT-DOC-11 | `03_System_Architecture/FT-DOC-11_Software_Architecture_Document.md` | Draft – for review | 0.3.0 |
| FT-DOC-12 | `03_System_Architecture/FT-DOC-12_IoT_Communication_Architecture.md` | Draft – for review | — |
| FT-DOC-15 | `03_System_Architecture/FT-DOC-15_Data_Flow_Diagrams.md` | Draft – for review | — |
| FT-DOC-16 | `04_Software_Design/FT-DOC-16_Use_Case_Diagram.md` | Draft – for review | — |
| FT-DOC-17 | `04_Software_Design/FT-DOC-17_Activity_Diagrams.md` | Draft – for review | — |
| FT-DOC-18 | `04_Software_Design/FT-DOC-18_Sequence_Diagrams.md` | Draft – for review | — |
| FT-DOC-19 | `04_Software_Design/FT-DOC-19_Component_Diagram.md` | Draft – for review | — |
| FT-DOC-20 | `03_System_Architecture/FT-DOC-20_Deployment_Architecture.md` | Draft – for review | — |
| ADR-001 | `03_System_Architecture/ADR-001-Technology-Stack.md` | Approved | 1.0.0 |

### 3.4 Batch 3 working documents (numbered tree per DEC-014)

| Folder | Files |
|---|---|
| `02_System_Architecture/` | 10 Markdown files |
| `03_UI_UX_Design/` | 9 Markdown files |
| `docs/diagrams/` | 40 `.mmd` sources + `README.md` + 12 category subfolders |

### 3.5 Other numbered-tree content present (outside Batch 3 scope)

`04_Database_Design/01_SQLite_Database_Architecture.md` is already at v0.2.0 (consolidated from ADR-001 and security files). The other 9 database files, 11 `06_Frontend_Development/` files and all other Batch 4+ folders are skeletons. This report does not review them.

## 4. Completion status of every Batch 3 document

Status key: `Skeleton` = placeholder with no design content. `Partial` = short consolidated summary that cites FT-DOC sources; missing most required sections. `NOT IMPLEMENTED` and `NOT VERIFIED` apply to all items.

### 4.1 System Architecture (`docs/02_System_Architecture/`)

| Doc ID | File | Version | Content state | Required 14 sections present | Missing required sections |
|---|---|---|---|---|---|
| PLAN-ARCH-01 | `01_System_Architecture_Overview.md` | 0.2.0 | Partial | Principles, layers, source-of-truth rules only | Scope, component responsibilities, dependencies, interfaces, data flow detail, security, error/failure handling, limitations, assumptions, acceptance criteria, references |
| PLAN-ARCH-02 | `02_High_Level_Architecture.md` | 0.1.0 | Skeleton | None | All |
| PLAN-ARCH-03 | `03_Low_Level_Architecture.md` | 0.1.0 | Skeleton | None | All |
| PLAN-ARCH-04 | `04_Technology_Stack.md` | 0.2.0 | Partial | Stack table, database rules, exclusions | Scope, component responsibilities, dependencies, interfaces, data flow, security detail, error/failure handling, limitations, assumptions, acceptance criteria, references |
| PLAN-ARCH-05 | `05_Architecture_Decision_Records.md` | 0.2.0 | Partial | ADR-001, DEC-014, open decision list | Full options/advantages/security/performance/maintainability/resource assessment for DEC-008, DEC-012, DEC-013 (and other open DECs) |
| PLAN-ARCH-06 | `06_Component_Architecture.md` | 0.2.0 | Partial | C-ID list, dependency rule | Boundaries, interfaces, dependencies, security, failure handling, limitations, assumptions, acceptance criteria, references; missing components listed in Section 5 |
| PLAN-ARCH-07 | `07_Data_Flow_Architecture.md` | 0.1.0 | Skeleton | None | All |
| PLAN-ARCH-08 | `08_Communication_Architecture.md` | 0.1.0 | Skeleton | None | All |
| PLAN-ARCH-09 | `09_Deployment_Architecture.md` | 0.2.0 | Partial | Environments, ports, start order | Scope, component responsibilities, interfaces, data flow, security detail, failure handling, limitations, assumptions, acceptance criteria, references; local vs production separation |
| PLAN-ARCH-10 | `10_Architecture_Diagrams.md` | 0.2.0 | Partial | Diagram source index table | Diagram purpose/explanation per figure, trust boundaries, missing diagram categories, corrected counts |

Architecture summary: 6 Partial (01, 04, 05, 06, 09, 10) and 4 Skeleton (02, 03, 07, 08). **0 complete. 0 approved for Batch 3.**

### 4.2 UI/UX Design (`docs/03_UI_UX_Design/`)

| Doc ID | File | Version | Content state | Missing |
|---|---|---|---|---|
| PLAN-UX-01 | `01_UI_UX_Guidelines.md` | 0.2.0 | Partial | Design principles detail, layout, navigation, loading/empty/error states, form validation, user feedback, security UI rules per module |
| PLAN-UX-02 | `02_Design_System.md` | 0.1.0 | Skeleton | All |
| PLAN-UX-03 | `03_Color_Typography_Standards.md` | 0.1.0 | Skeleton | All |
| PLAN-UX-04 | `04_Navigation_Structure.md` | 0.1.0 | Skeleton | All |
| PLAN-UX-05 | `05_Page_and_Screen_Specifications.md` | 0.1.0 | Skeleton | All (authentication, robot control, sensors, GPS, irrigation, battery/solar, Digital Twin, AI, reports, settings screens) |
| PLAN-UX-06 | `06_Dashboard_Design.md` | 0.2.0 | Partial | Detailed layout, widget specs, loading/empty/error states, role-based visibility, security rules, acceptance criteria |
| PLAN-UX-07 | `07_Responsive_Design.md` | 0.2.0 | Partial | Breakpoint table, component behaviour per breakpoint, test plan, acceptance criteria |
| PLAN-UX-08 | `08_Accessibility_Requirements.md` | 0.1.0 | Skeleton | All |
| PLAN-UX-09 | `09_UI_Component_Specifications.md` | 0.1.0 | Skeleton | All |

UI/UX summary: 3 Partial (01, 06, 07) and 6 Skeleton (02, 03, 04, 05, 08, 09). **0 complete. 0 approved for Batch 3.**

### 4.3 Diagram sources (`docs/diagrams/`)

- 40 `.mmd` files exist: 28 `flowchart`, 12 `sequenceDiagram`.
- 0 `classDiagram`, 0 `stateDiagram-v2`, 0 `erDiagram`.
- 12 category subfolders exist. Only `digital_twin/` contains a file (`PLAN-TW-05_Fig-1.mmd`). The other 11 contain only `.gitkeep`.
- Diagram sources are not rendered by a Mermaid tool yet. Diagram validity is `NOT VERIFIED`.
- `README.md` (FT-DGM-00) lists 40 sources and agrees with the file system.
- `10_Architecture_Diagrams.md` lists 39 sources and does not include `digital_twin/PLAN-TW-05_Fig-1.mmd`.

## 5. Existing diagram inventory and required-category coverage

### 5.1 Existing diagrams

| Group | Source files | Count |
|---|---|---|
| Stakeholder context | `FT-DOC-06_Stakeholder_Context.mmd` | 1 |
| System context | `FT-DOC-09_Fig-1.mmd` | 1 |
| Hardware blocks | `FT-DOC-10_Fig-1..2.mmd` | 2 |
| Backend/AI component view | `FT-DOC-11_Fig-1.mmd` | 1 |
| IoT communication | `FT-DOC-12_Fig-1..3.mmd` | 3 |
| Data flows (L0, L1, P3, P4, P5, P8) | `FT-DOC-15_Fig-1..6.mmd` | 6 |
| Use cases | `FT-DOC-16_Fig-1.mmd` | 1 |
| Activities (ACT-01..07) | `FT-DOC-17_Fig-1..7.mmd` | 7 |
| Sequences (SEQ-01..09) | `FT-DOC-18_Fig-1..9.mmd` | 9 |
| Component diagram | `FT-DOC-19_Fig-1.mmd` | 1 |
| Deployment | `FT-DOC-20_Fig-1.mmd` | 1 |
| Digital Twin sync | `digital_twin/PLAN-TW-05_Fig-1.mmd` | 1 |
| Security (baseline, threat, architecture, auth, IoT, incident response) | `SEC-BASE`, `SEC-TM`, `SEC-ARCH`, `SEC-AUTH`, `SEC-IOT`, `SEC-IR` | 6 |
| **Total** | | **40** |

### 5.2 Coverage against the 20 required Batch 3 diagram categories

| # | Required category | Existing coverage | Gap |
|---|---|---|---|
| 1 | System architecture diagrams | FT-DOC-09-1, FT-DOC-19-1 (draft) | No diagram maps the 15 required logical components and trust boundaries |
| 2 | High-level architecture diagram | FT-DOC-11-1 (backend/AI only) | No complete HLD for frontend, backend, data, IoT, hardware, AI, Twin |
| 3 | Low-level component diagrams | FT-DOC-19-1 (draft) | No internal layer/interface detail for service vs domain vs data access layers |
| 4 | Use case diagrams | FT-DOC-16-1 | Roles M01–M22 coverage needs check against approved scope |
| 5 | Activity diagrams | FT-DOC-17-1..7 | Covers login, telemetry, movement, irrigation, AI, E-stop; GPS, reports, settings, battery workflows not shown |
| 6 | Sequence diagrams | FT-DOC-18-1..9 | Covers login, telemetry, command/ACK, obstacle, irrigation, AI, E-stop, offline; GPS and status pages not shown |
| 7 | Class diagrams | **None** | Missing (0 `classDiagram`) |
| 8 | State diagrams | **None** | Missing (0 `stateDiagram-v2`) |
| 9 | Entity relationship diagrams | **None** in `docs/diagrams/` | Missing (0 `erDiagram`); detailed schema is Batch 4 |
| 10 | Data flow diagrams | FT-DOC-15-1..6 | Present; needs alignment with the 15 logical components |
| 11 | Deployment diagrams | FT-DOC-20-1 | Present (development); production/separate deployment view missing |
| 12 | MQTT communication diagrams | FT-DOC-12-1..3 | Present |
| 13 | Authentication flow diagrams | FT-DOC-17-1, FT-DOC-18-1, SEC-AUTH-1 | Present; needs alignment with DEC-007/DEC-012 |
| 14 | Robot control flow diagrams | FT-DOC-15-4, FT-DOC-17-3, FT-DOC-18-3 | Present; needs hardware limits marked as provisional |
| 15 | Sensor telemetry flow diagrams | FT-DOC-15-3, FT-DOC-17-2, FT-DOC-18-2, FT-DOC-18-4 | Present |
| 16 | Irrigation workflow diagrams | FT-DOC-15-5, FT-DOC-17-4, FT-DOC-18-5 | Present |
| 17 | Digital Twin synchronization diagrams | PLAN-TW-05-1 | Present but located under `digital_twin/` and missing from `10_Architecture_Diagrams.md` |
| 18 | AI/ML pipeline diagrams | FT-DOC-15-6, FT-DOC-17-5, FT-DOC-17-6, FT-DOC-18-6, FT-DOC-18-7 | Training pipeline (Colab side) not shown |
| 19 | Fault and emergency-stop flow diagrams | FT-DOC-17-7, FT-DOC-18-8, SEC-IR-1 | Present; fault/offline status handling needs check |
| 20 | Security trust-boundary diagrams | SEC-TM-1, SEC-ARCH-1, SEC-BASE-1, SEC-IOT-1 | Present; needs alignment with the Batch 3 architecture trust boundaries |

## 6. Missing information

| ID | Missing item | Needed for |
|---|---|---|
| GAP-01 | Architecture docs 02, 03, 07, 08 are skeletons with no design content | Batch 3 architecture |
| GAP-02 | Component model does not name all 15 required logical components. Missing: React component layer, application service layer vs domain/business logic layer, sensor and actuator subsystem boundary, file storage for permitted image/model artifacts, logging/monitoring/security components | ARCH-06, ARCH-03 |
| GAP-03 | No self-contained interfaces, data flow, error handling, limitations, assumptions and acceptance criteria in architecture docs | All ARCH docs |
| GAP-04 | Communication design detail: message format, validation responsibility, authentication, authorization, acknowledgement, timeout, retry, duplicate handling, reconnection and failure behavior across all paths. The FT-DOC-12 source has baseline content but the numbered-tree `08_Communication_Architecture.md` is a skeleton | ARCH-07, ARCH-08 |
| GAP-05 | SQLite architecture content required in Batch 3 (concurrency assumptions, WAL suitability, connection lifecycle, retention, backup, integrity) is not in `02_System_Architecture/`; partial content exists in `04_Database_Design/01` (Batch 4 scope) | ARCH-01..09 cross-reference, security review |
| GAP-06 | UX docs 02, 03, 04, 05, 08, 09 are skeletons. No design tokens, typography/colour values, breakpoints, accessibility requirements, loading/empty/error states, form validation rules, feedback patterns or screen specifications | UI/UX scope |
| GAP-07 | UI/UX scope lists screens for authentication, robot control, sensor monitoring, GPS tracking, irrigation, battery/solar, Digital Twin, AI prediction/advisory, reports and settings. These are not specified yet | PLAN-UX-05 |
| GAP-08 | Class diagrams, state diagrams and conceptual ERD for Batch 3 are missing | Diagram categories 7, 8, 9 |
| GAP-09 | Diagram sources are not grouped into the 12 category subfolders; only `digital_twin/` is used | Diagram organisation |
| GAP-10 | No Mermaid render/validation evidence exists | Diagram validation |
| GAP-11 | DEC-008, DEC-012, DEC-013 have no full option analysis in `05_Architecture_Decision_Records.md` | ARCH-05 |
| GAP-12 | OQ-011 (number of users and roles for demo) is needed by Batch 3 auth and UI permission design | PLAN-UX-05, ARCH-05 |
| GAP-13 | No separate production architecture vs local 8 GB development architecture is written | ARCH-09 |
| GAP-14 | Security design review against the 300 baseline controls cannot be completed until BLK-01 (checklist text and control register) is resolved. Do not claim controls are implemented or verified | Security review |

## 7. Inconsistencies and conflicts

| ID | Severity | Finding | Evidence | Required correction |
|---|---|---|---|---|
| IC-01 | Medium | `10_Architecture_Diagrams.md` reports 39 diagram sources and omits the Digital Twin diagram; the file system and `diagrams/README.md` have 40 | `10_Architecture_Diagrams.md` table total 39; `find docs/diagrams -name "*.mmd"` = 40 | Update table to 40 and add the `PLAN-TW-05_Fig-1.mmd` row |
| IC-02 | Medium | Skeleton text in 02/03/07/08 and UX 02/03/04/05/08/09 says "The existing FT documentation set remains the source of truth until the owner approves a merge (DEC-014)" and lists DEC-014 as open. DEC-014 is approved (2026-12-21): the numbered tree is the working structure | `FT-PM-03`, `FT-PM-01` Section 4B vs skeleton text | Replace stale text in every skeleton when the document is written. Do not cite DEC-014 as open |
| IC-03 | Low | FT-PM-01 records Batch 2 as Approved 2026-12-21, but the FT-DOC-07 header shows `Draft – for review` | `FT-PM-01` Section 5 vs `FT-DOC-07` header | Confirm approval status and align the header or the index. Do not change approval status without owner confirmation |
| IC-04 | Medium | Required 14 sections per architecture document are mostly missing. Current consolidated versions are summaries that defer to FT-DOC sources | Section 4.1 of this report | Write self-contained sections in each ARCH document with cross-references |
| IC-05 | Medium | Required UI/UX content categories are mostly missing. Six of nine UX docs are skeletons | Section 4.2 of this report | Write all UX docs against the 22 approved modules |
| IC-06 | Medium | Component ID list omits requested logical components: React component layer, explicit application service vs domain layers, file storage, logging/monitoring/security components, and a separate sensor/actuator subsystem | `06_Component_Architecture.md` vs Batch 3 architecture requirements | Add these components (or map them clearly to existing C-IDs) and their boundaries |
| IC-07 | High | Class, state and ERD diagram types do not exist in `docs/diagrams/` | Diagram type count: 0 each | Create them in Batch 3, with ERD kept conceptual until Batch 4 schema approval |
| IC-08 | Medium | Diagram subfolders are empty except `digital_twin/`; source files stay flat and documents point to flat paths | `docs/diagrams/` listing | Decide: keep flat paths or move to category subfolders and update `README.md`, documents and `10_Architecture_Diagrams.md` in one change. Moving requires owner confirmation because it changes paths |
| IC-09 | Low | `01_UI_UX_Guidelines.md` says full accessibility requirements "stay for a later review in 08_Accessibility_Requirements.md", but that file is still a skeleton | `01_UI_UX_Guidelines.md` vs `08_Accessibility_Requirements.md` | Write `08_Accessibility_Requirements.md` in Batch 3 and update the guideline reference |
| IC-10 | Low | Architecture docs use relative source references such as `03_System_Architecture/FT-DOC-09...` while the working docs are in `02_System_Architecture/` | ARCH docs Section 4 | Use full paths from `docs/`, e.g. `docs/03_System_Architecture/FT-DOC-09...`, or cross-links, consistently |
| IC-11 | Low | `10_Architecture_Diagrams.md` says "each document carries the same diagram inline", but the numbered-tree Batch 3 docs do not include any diagram inline | `10_Architecture_Diagrams.md` vs ARCH/UX docs | Add inline Mermaid or source references in the written docs, or change the statement to match reality |
| IC-12 | None found | Technology stack is consistent: SQLite only; no conflicting database or frontend baseline in active design text. Matches mention MongoDB/PostgreSQL/MySQL/Redis only as exclusions | Keyword search across `docs/` | None. Keep this rule in every new Batch 3 document |
| IC-13 | None found | No document claims `Implemented` or `Tested` for Batch 3 items | Search of status labels | None. Continue to label items `Proposed design`, `Pending decision` or `To be verified` |

## 8. Unresolved architecture decisions

All decisions below are `Pending decision` in FT-PM-03 unless stated. No user approval is invented. The working recommendation stays as recorded in FT-PM-03; the owner decides.

### 8.1 Decisions that block Batch 3 content

| ID | Question | Options | Recorded recommendation | Batch 3 impact | Status |
|---|---|---|---|---|---|
| DEC-008 | Frontend delivery for the Next.js app | (a) Next.js production build served by a local Next.js server on port 3000; (b) Next.js static export served by FastAPI on port 8000 | (b) Static export served by FastAPI (one port, less RAM on 8 GB laptop). Confirm in PH-02 | Deployment architecture, UI serving, WebSocket/API origin rules, UI/UX navigation assumptions | Pending decision |
| DEC-012 | Password hash function | (a) Argon2id via argon2-cffi; (b) bcrypt with cost factor | (a) Argon2id (OWASP first choice) | Authentication flow diagrams, login screen security notes, security architecture | Pending decision |
| DEC-013 | Security tool set and scan timing | (a) Gitleaks, Bandit, pip-audit, npm audit per phase exit + OWASP ZAP baseline at PH-06, PH-09, PH-14; (b) add Semgrep, OSV-Scanner and container scanners now | (a) Fits Python + Next.js, no containers | Deployment/security architecture, security design review, acceptance criteria | Pending decision |

### 8.2 Other open decisions that touch Batch 3

| ID | Topic | Current proposal | Batch 3 effect | Status |
|---|---|---|---|---|
| DEC-001 | Batch placement of FT-DOC-13/14 | Batch 6 | Batch 3 docs reference Digital Twin and AI architecture as Batch 6; keep that split unless owner changes it | Pending decision |
| DEC-002 | Training framework | PyTorch | AI/ML pipeline diagram and AI advisory notes | Pending decision |
| DEC-003 | MQTT broker host | Local Mosquitto | Communication and deployment architecture | Pending decision |
| DEC-005 | Simulator approach | MQTT simulator with same schema | Data flow and simulated/measured labels | Pending decision |
| DEC-006 | WebSocket transport | FastAPI native WebSocket | Communication architecture and UI live updates | Pending decision |
| DEC-007 | Roles and tokens | Multi-user with roles (admin, operator, viewer), JWT | Auth flow, UI permission-aware screens, navigation | Pending decision |
| DEC-009 | AI inference location | Local inference service | Deployment architecture, AI screens, failure behavior | Pending decision |
| DEC-010 | Hardware purchase trigger | After PH-09 | Hardware limits remain provisional in architecture and diagrams | Pending decision |
| DEC-011 | Security folder link | `15_Security_and_Privacy/` is the working set | Security references in Batch 3 docs | Pending decision |
| — | OQ-011 | How many users and roles for demo | Auth and permission UI design | Open |

DEC-004 is closed by ADR-001 (SQLite only). DEC-014 is approved (numbered tree is the working structure). Both remain the baseline.

### 8.3 Approval gate needed before writing

Batch 3 cannot finalize deployment, authentication and security-test content until the owner records decisions for DEC-008, DEC-012 and DEC-013 (or confirms that the recorded recommendations are approved). Writing can start on documents that do not depend on these three, while the decisions stay `Pending decision` in the text.

## 9. Required corrections (document-by-document plan)

| Document | Required work | Depends on |
|---|---|---|
| `01_System_Architecture_Overview.md` | Expand to full 14-section document: scope, 15 logical components overview, boundaries, data flow, security, failure handling, limitations, assumptions, acceptance criteria, references. Keep existing principles and source-of-truth rules | DEC-008 (serving) |
| `02_High_Level_Architecture.md` | Replace skeleton with HLD: layers, components, trust boundaries, interfaces, diagram reference, security, failure handling, limitations, assumptions, acceptance criteria | — |
| `03_Low_Level_Architecture.md` | Replace skeleton with LLD: FastAPI layering (router, application service, domain, SQLAlchemy repository/model), internal interfaces, transaction boundaries, validation flow, error mapping | DEC-006 (optional) |
| `04_Technology_Stack.md` | Expand to 14-section format: dependency table with status (approved/pending), version pinning approach, compatibility, security, limitations, assumptions, acceptance criteria | DEC-012, DEC-013 |
| `05_Architecture_Decision_Records.md` | Remove stale DEC-014 open reference; add full ADR-style analysis (question, options, pros/cons, security, performance, maintainability, resources, dependencies, recommendation, approval status) for DEC-008, DEC-012, DEC-013 and summarize other open DECs affecting architecture | Owner approval |
| `06_Component_Architecture.md` | Add missing components (React component layer, service/domain layers, file storage, logging/monitoring/security, sensor/actuator subsystem); add boundaries, interfaces, dependency rules, failure handling, assumptions, acceptance criteria | DEC-007 |
| `07_Data_Flow_Architecture.md` | Replace skeleton: all nine required flows (browser-backend, backend-SQLite, backend-MQTT, MQTT-ESP32, ESP32-sensor, ESP32-actuator, backend-AI, backend-Twin, historical telemetry) with data classes (measured/simulated/command/ACK/estimated/verified state), direction, format reference, validation owner, security, failure handling, assumptions, acceptance criteria | DEC-005, DEC-009 |
| `08_Communication_Architecture.md` | Replace skeleton: full communication matrix (format, auth, authz, ACK, timeout, retry, duplicates, reconnect, failure behavior) for each path; trust boundaries; MQTT/WebSocket security; no unsafe automatic retry of physical commands | DEC-003, DEC-006 |
| `09_Deployment_Architecture.md` | Expand: local 8 GB development and separate production architecture; processes, ports, start order, configuration variable names, backup, security, update/rollback, failure handling, assumptions, acceptance criteria | DEC-008 |
| `10_Architecture_Diagrams.md` | Correct count to 40 and add Digital Twin diagram; add purpose/explanation and trust boundaries per figure; link to new class/state/ERD diagrams; resolve flat vs subfolder path rule | IC-08 decision |
| `01_UI_UX_Guidelines.md` | Expand design principles, layout, states, validation, feedback and security UI rules; fix stale accessibility reference | — |
| `02_Design_System.md` | Replace skeleton: tokens, spacing, components, states, patterns, with CSS implementation notes | PLAN-UX-03 |
| `03_Color_Typography_Standards.md` | Replace skeleton: colour roles with contrast values, status colours paired with text/icon, typography scale, local fonts only (no external font or CDN) | NFR-USE |
| `04_Navigation_Structure.md` | Replace skeleton: navigation tree mapped to M01–M22, role-based visibility (not authorization), desktop/mobile behaviour | DEC-007 |
| `05_Page_and_Screen_Specifications.md` | Replace skeleton: screen specs for auth, dashboard, robot control, sensors, GPS map, irrigation, tank, battery/solar, Twin, AI screens, history/analytics, reports, settings, alerts, safety; loading/empty/error states; form validation; confirmations; simulated/uncertain labels | DEC-007, DEC-008 |
| `06_Dashboard_Design.md` | Expand layout, widgets, states, polling/WebSocket behavior, role visibility, security notes, acceptance criteria | DEC-006 |
| `07_Responsive_Design.md` | Expand breakpoints (360 px minimum, 1366 px laptop), per-panel behaviour, chart/map/Twin rules, touch targets, test plan, acceptance criteria | — |
| `08_Accessibility_Requirements.md` | Replace skeleton: keyboard, focus, contrast, non-colour cues, ARIA/semantic labels, reduced motion, touch targets, acceptance criteria | PLAN-UX-03 |
| `09_UI_Component_Specifications.md` | Replace skeleton: component catalogue (cards, value tiles, tables, banners, modals, confirm dialogs, forms, status chips, charts, map, Twin panel), props, states, validation and accessibility rules | PLAN-UX-02 |
| Diagrams `docs/diagrams/` | Add class, state and conceptual ERD diagrams; add missing workflow diagrams (GPS, battery/solar, reports, settings, AI training pipeline); validate all 40+ sources with a Mermaid renderer; align `README.md`, `10_Architecture_Diagrams.md` and inline captions | Diagram path rule |

## 10. Proposed execution sequence

The work follows the required 10 steps. Each gate needs explicit owner approval. No step starts Batch 4.

| Step | Work | Output | Gate |
|---|---|---|---|
| 1 | Inspect existing docs and produce this review report | `12_Batch_3_Review_Report.md` | **G1: Owner reviews this report and approves the correction plan** |
| 2 | Confirm missing documents/sections and open decisions | Updated gap list in this report if needed | G1 |
| 3 | Finalize document-by-document correction plan and path rule for diagrams | Correction plan in this report | G1 |
| 4 | Resolve technical inconsistencies and confirm DEC-008, DEC-012, DEC-013, DEC-007, OQ-011 | Decision register update (owner approval only) | G2: Owner records decisions |
| 5 | Review and update all 10 architecture documents (`02_System_Architecture/`) | ARCH-01..10 v1.0.0 draft for review | — |
| 6 | Review and update all 9 UI/UX documents (`03_UI_UX_Design/`) | UX-01..09 v1.0.0 draft for review | G3: Owner reviews architecture + UI/UX |
| 7 | Create and validate UML and architecture diagrams; update `diagrams/README.md` | Complete Mermaid sources + rendered check evidence | — |
| 8 | Security and safety design review against security files and 300-control framework; record status accurately (`NOT VERIFIED` where evidence absent) | Security design review | — |
| 9 | Cross-document consistency check (module IDs, component IDs, DEC IDs, stack, labels, paths, diagram counts) | Consistency report | — |
| 10 | Produce final Batch 3 completion report and acceptance checklist; list unresolved issues | Deliverables 1–10 | **G4: Owner approves Batch 3** |

## 11. Batch 3 deliverables tracker

| # | Deliverable | Status |
|---|---|---|
| 1 | Batch 3 review report | Draft created (this file) – for review |
| 2 | Updated architecture documentation | Not started (skeletons/partial exist) |
| 3 | Updated UI/UX documentation | Not started (skeletons/partial exist) |
| 4 | Complete UML and architecture diagram sources | Partial: 40 exist; class, state, ERD missing; validation not done |
| 5 | Architecture decision register updates | Not started (DEC-008, DEC-012, DEC-013 analysis pending) |
| 6 | Cross-document consistency report | Not started |
| 7 | Security design review | Not started (blocked in part by BLK-01) |
| 8 | Unresolved issues register | Not started |
| 9 | Batch 3 acceptance checklist | Not started |
| 10 | Final Batch 3 completion report | Not started |

## 12. Review gate G1 – decision needed from the owner

1. Approve this review report and the correction plan in Section 9.
2. Confirm decisions for DEC-008, DEC-012 and DEC-013 (or confirm they stay open and are written as `Pending decision`).
3. Confirm the diagram path rule (keep flat paths vs move sources into the 12 category subfolders).
4. Confirm whether the Batch 3 architecture/UI documents replace the FT-DOC Batch 3 content as the working set (per approved DEC-014) with the FT-DOC set kept as reference.

After G1 approval, the next step is the document-by-document correction plan and architecture updates (Steps 2–5). Batch 4, coding, hardware purchase and AI training do not start.

## 13. References

- `00_Project_Management/FT-PM-01_Documentation_Master_Index.md`
- `00_Project_Management/FT-PM-02_Document_Control_and_Naming_Standard.md`
- `00_Project_Management/FT-PM-03_Decision_Register.md`
- `00_Project_Management/FT-PM-04_Assumptions_Register.md`
- `03_System_Architecture/ADR-001-Technology-Stack.md`
- `03_System_Architecture/FT-DOC-09_System_Architecture_Document.md`
- `03_System_Architecture/FT-DOC-11_Software_Architecture_Document.md`
- `03_System_Architecture/FT-DOC-12_IoT_Communication_Architecture.md`
- `03_System_Architecture/FT-DOC-15_Data_Flow_Diagrams.md`
- `03_System_Architecture/FT-DOC-20_Deployment_Architecture.md`
- `02_Requirements/FT-DOC-07_Requirements_Specification.md`
- `15_Security_and_Privacy/00_SECURITY_FRAMEWORK_BASELINE.md`
- `diagrams/README.md`

## 14. Status

Review report only. Status: `Draft – for review`. No document is `Implemented` or `Tested`. Batch 3 is not approved.
