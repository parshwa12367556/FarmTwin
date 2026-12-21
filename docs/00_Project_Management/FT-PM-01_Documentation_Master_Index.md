# FT-PM-01 – Documentation Master Index

| Field | Value |
|---|---|
| Document ID | FT-PM-01 |
| Title | Documentation Master Index |
| Version | 0.6.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (Batch 1) |
| 0.2.0 | 2026-12-21 | Developer | Added Batch 3 states and the 15_Security_and_Privacy security set |
| 0.3.0 | 2026-12-21 | Developer | Added ADR-001 document; recorded ADR-001 stack change (Next.js frontend, SQLite only) |
| 0.4.0 | 2026-12-21 | Developer | Security folder: design files 06–14 and templates 16–22 created (21 of 23 files) |
| 0.5.0 | 2026-12-21 | Developer | Added Section 4B: numbered documentation tree (177 files + 12 diagram subfolders); security placeholders 01/03 |
| 0.6.0 | 2026-12-21 | Developer | DEC-014 approved: numbered tree is the working structure; content consolidated into related skeletons |

## 1. Purpose

This index is the single entry point to the FarmTwin documentation set. It lists every planned document, its ID, its folder, its batch and its current state. It does not replace any document.

## 2. How to read this index

- **Document ID** – permanent identifier. IDs do not change when a document moves folder.
- **Batch** – the documentation batch in which the document is planned (see Section 5).
- **State** – current progress of the document:
  - `Created` – file exists with at least a draft.
  - `Planned` – not yet written.
- A `Created` document is **not** evidence that the feature it describes is implemented or tested. See the item labels in FT-PM-02.

## 3. Document map (69 deliverables)

### A. Project foundation

| Doc ID | Deliverable | Folder | Batch | State |
|---|---|---|---|---|
| FT-DOC-01 | Project Overview and Abstract | 01_Project_Foundation | 1 | Created |
| FT-DOC-02 | Problem Statement | 01_Project_Foundation | 1 | Created |
| FT-DOC-03 | Objectives and Scope | 01_Project_Foundation | 1 | Created |
| FT-DOC-04 | Existing System and Proposed System | 01_Project_Foundation | 1 | Created |
| FT-DOC-05 | Project Feasibility Study | 01_Project_Foundation | 1 | Created |
| FT-DOC-06 | Stakeholder and User Requirements | 01_Project_Foundation | 1 | Created |
| FT-DOC-07 | Functional and Non-Functional Requirements | 02_Requirements | 2 | Created |
| FT-DOC-08 | Scope Exclusions and Assumptions | 01_Project_Foundation | 2 | Created |

### B. Architecture and design

| Doc ID | Deliverable | Folder | Batch | State |
|---|---|---|---|---|
| FT-DOC-09 | System Architecture Document | 03_System_Architecture | 3 | Created |
| FT-DOC-10 | Hardware Architecture Document | 05_Hardware_Design | 3 | Created |
| FT-DOC-11 | Software Architecture Document | 03_System_Architecture | 3 | Created |
| FT-DOC-12 | IoT Communication Architecture | 03_System_Architecture | 3 | Created |
| FT-DOC-13 | Digital Twin Architecture | 08_Digital_Twin | 6 | Planned |
| FT-DOC-14 | AI/ML Architecture | 09_AI_and_ML | 6 | Planned |
| FT-DOC-15 | Data Flow Diagrams | 03_System_Architecture | 3 | Created |
| FT-DOC-16 | UML Use Case Diagram | 04_Software_Design | 3 | Created |
| FT-DOC-17 | UML Activity Diagrams | 04_Software_Design | 3 | Created |
| FT-DOC-18 | UML Sequence Diagrams | 04_Software_Design | 3 | Created |
| FT-DOC-19 | UML Component Diagram | 04_Software_Design | 3 | Created |
| FT-DOC-20 | Deployment Architecture | 03_System_Architecture | 3 | Created |

### C. Database and API

| Doc ID | Deliverable | Folder | Batch | State |
|---|---|---|---|---|
| FT-DOC-21 | Database Design Document | 06_Database_and_API | 4 | Planned |
| FT-DOC-22 | Entity Relationship Diagram | 06_Database_and_API | 4 | Planned |
| FT-DOC-23 | Database Table and Field Dictionary | 06_Database_and_API | 4 | Planned |
| FT-DOC-24 | API Specification | 06_Database_and_API | 4 | Planned |
| FT-DOC-25 | MQTT Topic and Message Specification | 06_Database_and_API | 4 | Planned |
| FT-DOC-26 | WebSocket Event Specification | 06_Database_and_API | 4 | Planned |
| FT-DOC-27 | Sensor Data Format Specification | 06_Database_and_API | 4 | Planned |

### D. Hardware and firmware

| Doc ID | Deliverable | Folder | Batch | State |
|---|---|---|---|---|
| FT-DOC-28 | Hardware Bill of Materials Template | 05_Hardware_Design | 5 | Planned |
| FT-DOC-29 | Component Selection and Verification Checklist | 05_Hardware_Design | 5 | Planned |
| FT-DOC-30 | GPIO Mapping Document | 05_Hardware_Design | 5 | Planned |
| FT-DOC-31 | Power Budget and Electrical Safety Document | 05_Hardware_Design | 5 | Planned |
| FT-DOC-32 | Circuit and Wiring Design Plan | 05_Hardware_Design | 5 | Planned |
| FT-DOC-33 | ESP32 Firmware Architecture | 07_IoT_and_Firmware | 5 | Planned |
| FT-DOC-34 | Sensor Calibration and Testing Plan | 07_IoT_and_Firmware | 5 | Planned |
| FT-DOC-35 | Hardware Assembly and Integration Plan | 05_Hardware_Design | 5 | Planned |

### E. AI/ML

| Doc ID | Deliverable | Folder | Batch | State |
|---|---|---|---|---|
| FT-DOC-36 | AI Dataset Requirements | 09_AI_and_ML | 6 | Planned |
| FT-DOC-37 | Dataset Collection and Licensing Plan | 09_AI_and_ML | 6 | Planned |
| FT-DOC-38 | Data Preprocessing and Quality Assurance Plan | 09_AI_and_ML | 6 | Planned |
| FT-DOC-39 | AI Model Training Plan | 09_AI_and_ML | 6 | Planned |
| FT-DOC-40 | Model Evaluation and Validation Plan | 09_AI_and_ML | 6 | Planned |
| FT-DOC-41 | AI API Integration Specification | 09_AI_and_ML | 6 | Planned |
| FT-DOC-42 | Crop Advisory Knowledge Base Specification | 09_AI_and_ML | 6 | Planned |
| FT-DOC-43 | AI Limitations and Responsible-Use Document | 09_AI_and_ML | 6 | Planned |

### F. Security and testing

| Doc ID | Deliverable | Folder | Batch | State |
|---|---|---|---|---|
| FT-DOC-44 | Threat Model and Security Requirements | 10_Security | 7 | Planned |
| FT-DOC-45 | Authentication and Authorization Design | 10_Security | 7 | Planned |
| FT-DOC-46 | IoT Communication Security | 10_Security | 7 | Planned |
| FT-DOC-47 | Input Validation and API Security | 10_Security | 7 | Planned |
| FT-DOC-48 | Privacy and Data Protection | 10_Security | 7 | Planned |
| FT-DOC-49 | Software Test Strategy | 11_Testing_and_Validation | 7 | Planned |
| FT-DOC-50 | API Test Plan | 11_Testing_and_Validation | 7 | Planned |
| FT-DOC-51 | Database Test Plan | 11_Testing_and_Validation | 7 | Planned |
| FT-DOC-52 | MQTT and Integration Test Plan | 11_Testing_and_Validation | 7 | Planned |
| FT-DOC-53 | Hardware Test Plan | 11_Testing_and_Validation | 7 | Planned |
| FT-DOC-54 | AI Model Test Plan | 11_Testing_and_Validation | 7 | Planned |
| FT-DOC-55 | Digital Twin Synchronization Test Plan | 11_Testing_and_Validation | 7 | Planned |
| FT-DOC-56 | Final System Acceptance Test Plan | 11_Testing_and_Validation | 7 | Planned |

### G. Project execution

| Doc ID | Deliverable | Folder | Batch | State |
|---|---|---|---|---|
| FT-DOC-57 | Development Roadmap | 12_Implementation | 8 | Planned |
| FT-DOC-58 | Fourteen-Phase Implementation Plan | 12_Implementation | 8 | Planned |
| FT-DOC-59 | Module-wise Task Breakdown | 12_Implementation | 8 | Planned |
| FT-DOC-60 | Software and Hardware Dependency Matrix | 12_Implementation | 8 | Planned |
| FT-DOC-61 | Risk Register | 00_Project_Management | 8 | Planned |
| FT-DOC-62 | Cost Estimation Template | 00_Project_Management | 8 | Planned |
| FT-DOC-63 | Project Progress Tracker | 00_Project_Management | 8 | Planned |
| FT-DOC-64 | Test Evidence Register | 11_Testing_and_Validation | 8 | Planned |
| FT-DOC-65 | Final Demonstration Plan | 12_Implementation | 8 | Planned |
| FT-DOC-66 | Installation and Deployment Guide | 13_Deployment_and_User_Guides | 8 | Planned |
| FT-DOC-67 | User Manual | 13_Deployment_and_User_Guides | 8 | Planned |
| FT-DOC-68 | Maintenance and Troubleshooting Guide | 13_Deployment_and_User_Guides | 8 | Planned |
| FT-DOC-69 | Final Project Report Structure | 14_Final_Report | 8 | Planned |

## 4. Management documents

| Doc ID | Document | Folder | State |
|---|---|---|---|
| FT-PM-01 | Documentation Master Index | 00_Project_Management | Created |
| FT-PM-02 | Document Control and Naming Standard | 00_Project_Management | Created |
| FT-PM-03 | Decision Register | 00_Project_Management | Created |
| FT-PM-04 | Assumptions Register | 00_Project_Management | Created |
| FT-PM-05 | Glossary and Terminology | 00_Project_Management | Created |
| ADR-001 | Technology Stack Decision (Approved baseline, closes DEC-004) | 03_System_Architecture | Approved |

## 4A. Security documentation set (15_Security_and_Privacy)

Added by the owner security addendum (2026-12-21). This set is in addition to the 69 deliverables. It is the working security set (link to `10_Security/` FT-DOC-44..49 is DEC-011). Baseline: Universal Software Security Framework V1.0 (SEC-001..SEC-300) plus FarmTwin additions SEC-301..SEC-360. Rules: `15_Security_and_Privacy/00_SECURITY_FRAMEWORK_BASELINE.md`.

| File | Content | State |
|---|---|---|
| `00_SECURITY_FRAMEWORK_BASELINE.md` | Rules, lifecycle, inventory, schedule | Created |
| `01_UNIVERSAL_SECURITY_CHECKLIST.md` | Exact copy of 300-item checklist | Placeholder only – source text missing (BLK-01) |
| `02_FARMTWIN_SECURITY_REQUIREMENTS.md` | SEC-301..SEC-360 | Created |
| `03_SECURITY_CONTROL_REGISTER.csv` | 17-column control register | Header row only, 0 rows – needs the 300-item text (BLK-01) |
| `04_THREAT_MODEL.md` | Assets, boundaries, attack surface, 26 threats | Created |
| `05_SECURITY_ARCHITECTURE.md` | Control layers, phase gates, tools, acceptance criteria | Created |
| `06_AUTHENTICATION_AND_AUTHORIZATION.md` | Auth design | Created |
| `07_API_AND_WEBSOCKET_SECURITY.md` | API and WS security | Created |
| `08_MQTT_AND_ESP32_SECURITY.md` | Broker and firmware security | Created |
| `09_DATABASE_AND_DATA_SECURITY.md` | Database security (ADR-001) | Created |
| `10_SECRETS_AND_DEPENDENCY_MANAGEMENT.md` | Secrets and dependencies | Created |
| `11_AI_AND_ML_SECURITY.md` | AI security | Created |
| `12_DIGITAL_TWIN_SECURITY.md` | Twin security | Created |
| `13_HARDWARE_AND_PHYSICAL_SAFETY.md` | Hardware safety | Created |
| `14_PRIVACY_AND_DATA_PROTECTION.md` | Privacy | Created |
| `15_SECURITY_TEST_PLAN.md` | 63 security tests ST-... and schedule | Created |
| `16_SECURITY_AUDIT_REPORT.md` | Audit report | Created – template, no audit run |
| `17_VULNERABILITY_REGISTER.md` | Findings register | Created – empty register |
| `18_SECURITY_INCIDENT_RESPONSE.md` | Incident response | Created |
| `19_BACKUP_AND_RECOVERY_SECURITY.md` | Backup security | Created |
| `20_DEPENDENCY_AUDIT_REPORT.md` | Scan evidence | Created – template, no scan run |
| `21_SECRETS_SCAN_REPORT.md` | Scan evidence | Created – template, no scan run |
| `22_PRODUCTION_SECURITY_ACCEPTANCE.md` | Release acceptance | Created – template, not started |

## 4B. Numbered documentation tree (added 2026-12-21)

A second documentation tree was requested by the owner on 2026-12-21. All paths exist. **DEC-014 is approved (2026-12-21): this numbered tree is the working structure for Batch 4 and later batches.** Related skeletons are filled from the existing FT-DOC / FT-PM content. Skeletons without existing content stay as skeletons until their batch is written. The FT-DOC / FT-PM documents stay in the repository as reference; no topic may have conflicting content in the two sets. Files keep provisional IDs `PLAN-<AREA>-<nn>` until a final ID rule is approved.

| Folder | Files | State |
|---|---|---|
| `00_Project_Management/` | 11 | Skeleton created (next to FT-PM-01..05) |
| `01_Requirements_and_Analysis/` | 12 md + 1 CSV matrix | Skeleton created; CSV header only |
| `02_System_Architecture/` | 10 | Skeleton created |
| `03_UI_UX_Design/` | 9 | Skeleton created |
| `04_Database_Design/` | 10 | Skeleton created (ADR-001 applies: SQLite only) |
| `05_Backend_and_API/` | 13 | Skeleton created |
| `06_Frontend_Development/` | 11 | Skeleton created (Next.js, React, TypeScript, CSS) |
| `07_IoT_and_Communication/` | 11 | Skeleton created |
| `08_Hardware_and_Electronics/` | 15 | Skeleton created |
| `09_Firmware_Development/` | 11 | Skeleton created |
| `10_Digital_Twin/` | 10 | Skeleton created |
| `11_AI_and_Machine_Learning/` | 17 | Skeleton created |
| `12_Testing_and_Quality_Assurance/` | 13 md + 2 CSV | Skeleton created; CSVs header only |
| `13_Deployment_and_Maintenance/` | 11 | Skeleton created |
| `14_Final_Report_and_Delivery/` | 10 | Skeleton created |
| `15_Security_and_Privacy/` | 23 | Already created in the security work; 01 and 03 are placeholders (BLK-01) |
| `diagrams/` subfolders | 12 folders with `.gitkeep` | Created: `system_architecture`, `use_case`, `data_flow`, `database_erd`, `api_sequence`, `mqtt_communication`, `hardware_circuit`, `firmware_flow`, `digital_twin`, `ai_ml_pipeline`, `security_threat_model`, `deployment` |

Totals: 177 files in the numbered tree (174 Markdown skeletons + 3 header-only CSV) plus 23 security files and 12 diagram subfolders. Rules (after DEC-014):

1. New Batch 4+ documents are written in this numbered tree (for example `04_Database_Design/`, `05_Backend_and_API/`, `07_IoT_and_Communication/`).
2. Filled documents cite the source FT document and use the same IDs (FR, NFR, SEC, ST, DEC, ASM, OQ).
3. No file carries `Implemented`, `Tested` or a result claim without evidence.
4. `PLAN-xx-nn` IDs stay provisional until the owner approves a final ID rule.

## 5. Documentation batches

| Batch | Scope | Documents | Status |
|---|---|---|---|
| S | Security baseline and security-by-design set | `15_Security_and_Privacy/` 23 files, SEC-001..SEC-360 | Draft created – for review; 21 of 23 files created; 2 blocked (BLK-01) |
| 1 | Project foundation and project management | FT-PM-01..05, FT-DOC-01..06 | Approved 2026-12-21; updated with security baseline 2026-12-21 |
| 2 | Requirements and scope | FT-DOC-07, FT-DOC-08 | Approved 2026-12-21 |
| 3 | System architecture and design | FT-DOC-09..12, FT-DOC-15..20 | Draft created – for review |
| 4 | Database, API, MQTT and WebSocket specifications | FT-DOC-21..27 | Not started |
| 5 | Hardware, electrical and firmware | FT-DOC-28..35 | Not started |
| 6 | Digital Twin and AI/ML | FT-DOC-13, FT-DOC-14, FT-DOC-36..43 | Not started |
| 7 | Security, testing and validation | FT-DOC-44..56 | Not started |
| 8 | Implementation, deployment and final report | FT-DOC-57..69 | Not started |

Note: FT-DOC-13 (Digital Twin Architecture) and FT-DOC-14 (AI/ML Architecture) are placed in Batch 6, not Batch 3, to match the batch scope you set. This placement is a pending decision (see FT-PM-03, DEC-001).

## 6. Repository state at Batch 1

| Item | State |
|---|---|
| `FarmTwin/README.md` | Exists, empty |
| `FarmTwin/requirements.txt` | Exists, empty |
| `FarmTwin/.gitignore` | Exists, empty |
| `FarmTwin/docs/` | Created in Batch 1; 15_Security_and_Privacy added 2026-12-21 |
| `FarmTwin/docs/15_Security_and_Privacy/` | 21 of 23 security files created; checklist (01) and CSV register (03) blocked (BLK-01); report templates 16, 17, 20, 21, 22 hold no results |
| Application source code | Not present |
| Hardware | Not purchased |
| Implementation or test evidence | None |

## 7. Open items

- Approve this index and the document set.
- Approve DEC-001 (batch placement of FT-DOC-13 and FT-DOC-14).
- **BLK-01:** place the original 300-item checklist text in the project (as `01_UNIVERSAL_SECURITY_CHECKLIST.md` or a source file). The applicability mapping and the CSV register wait for it.
- DEC-004 is closed by ADR-001 (SQLite only). Batch 4 documents must follow ADR-001 (database rules DBR-01..DBR-10). DEC-008 (Next.js delivery) is pending with revised options.
- DEC-014 is closed: the numbered tree is the working structure. Batch 4 writes into `04_Database_Design/`, `05_Backend_and_API/` and `07_IoT_and_Communication/`.
- Approve DEC-011 (link of `10_Security/` to `15_Security_and_Privacy/`), DEC-012 (password hash) and DEC-013 (security tools).
- All other open items are in FT-PM-03 and FT-PM-04.
