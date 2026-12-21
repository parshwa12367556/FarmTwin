# FT-PM-03 – Decision Register

| Field | Value |
|---|---|
| Document ID | FT-PM-03 |
| Title | Decision Register |
| Version | 0.6.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | All FarmTwin technical choices |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (Batch 1) |
| 0.2.0 | 2026-12-21 | Developer | Added security baseline BAS-09 and DEC-011..DEC-013 (security addendum) |
| 0.3.0 | 2026-12-21 | Developer | Recorded ADR-001 (SQLite only); DEC-004 closed as approved |
| 0.4.0 | 2026-12-21 | Developer | Updated ADR-001 with final stack (Next.js, React, TypeScript, CSS); updated BAS-01, BAS-10, DEC-008, DEC-013 |
| 0.5.0 | 2026-12-21 | Developer | Added DEC-014: relation between the FT-DOC set and the new numbered documentation tree |
| 0.6.0 | 2026-12-21 | Developer | DEC-014 approved: numbered tree is the working structure; consolidation of existing content into skeletons started |

## 1. Purpose

This register lists technical choices that are open or that need the project owner's approval. A decision stays `Pending decision` until the owner approves one option in writing. The selected option is then recorded here and becomes the baseline in the related document.

## 2. Status values

| Status | Meaning |
|---|---|
| Pending decision | Open. Needs owner approval. |
| Approved | Owner approved the selected option. |
| Deferred | Moved to a later phase. |
| Withdrawn | No longer needed. |

## 3. Decision log

| ID | Topic | Options | Recommendation | Blocks | Status |
|---|---|---|---|---|---|
| DEC-001 | Batch placement of FT-DOC-13 (Digital Twin Architecture) and FT-DOC-14 (AI/ML Architecture) | (a) Batch 6 as listed in FT-PM-01; (b) Batch 3 with the other architecture documents | (a) Batch 6, to match the approved batch scope | Batch 3 and Batch 6 planning | Pending decision |
| DEC-002 | Deep-learning framework | (a) PyTorch; (b) TensorFlow / Keras | (a) PyTorch, for simple Colab workflows and good transfer-learning support. Final choice after a small comparison. | FT-DOC-39, FT-DOC-41, M19–M22 | Pending decision |
| DEC-003 | MQTT broker location for development | (a) Mosquitto on the laptop; (b) Mosquitto on a cloud host | (a) Local Mosquitto first. It works offline and on 8 GB RAM. | FT-DOC-12, FT-DOC-25, M12 | Pending decision |
| DEC-004 | Database engine for the final version | (a) SQLite only; (b) SQLite for development, PostgreSQL for final deployment | (a) SQLite only, unless concurrency or data size needs more. Revisit after load measurement. | FT-DOC-21, FT-DOC-20 | Approved – ADR-001 (SQLite only) |
| DEC-005 | Sensor telemetry source before hardware arrives | (a) A Python simulator that publishes MQTT messages with the same schema as the firmware; (b) recorded fixture files replayed into MQTT | (a) MQTT simulator, since it exercises the full path. Fixture replay stays as a second source. | PH-05, PH-08, M04, M05, M12 | Pending decision |
| DEC-006 | WebSocket transport | (a) FastAPI native WebSocket; (b) separate Socket.IO service | (a) FastAPI native WebSocket, one process, one framework | FT-DOC-26, M11, M03 | Pending decision |
| DEC-007 | User authentication method | (a) Single-admin login with JWT; (b) multi-user with roles (admin, operator, viewer) | (b) Roles are needed by M01 anyway. JWT access token and refresh token. | FT-DOC-45, M01 | Pending decision |
| DEC-008 | Frontend delivery for the Next.js app | (a) Next.js production build served by a local Next.js server on port 3000; (b) Next.js static export served by FastAPI on port 8000 | (b) Static export served by FastAPI keeps one backend port for REST, WebSocket and pages, and avoids running a Node server beside FastAPI on the 8 GB laptop. Confirm in PH-02. | PH-02, PH-03, FT-DOC-20 | Pending decision |
| DEC-009 | AI inference location | (a) Backend API calls a local Python inference service; (b) cloud inference API | (a) Local service first. It works offline for the demo. Cloud stays an option only if latency or laptop RAM blocks local inference. | FT-DOC-14, FT-DOC-41, M19–M21 | Pending decision |
| DEC-010 | Hardware purchase trigger | (a) After PH-09 (Digital Twin with simulated data); (b) earlier | (a) Buy after simulated end-to-end flow passes, so the design is tested before money is spent. | PH-13, FT-DOC-28..35 | Pending decision |
| DEC-011 | Link between the planned `10_Security/` set (FT-DOC-44..49) and the new `15_Security_and_Privacy/` set of 23 security files | (a) `15_Security_and_Privacy/` is the working security set; FT-DOC-44..48 become pointer documents that map to files 04, 06, 07, 08, 14 and keep their IDs; (b) keep both sets fully separate | (a) One source of truth per topic; no duplicate documents. FT-DOC-49 (test strategy) links to file `15_SECURITY_TEST_PLAN.md`. | Batch 7 plan, FT-PM-01, FT-PM-02 | Pending decision |
| DEC-012 | Password hash function | (a) Argon2id (via argon2-cffi); (b) bcrypt with an appropriate cost factor | (a) Argon2id is the current OWASP first choice and is simple in Python. Choose bcrypt only if the library cannot be pinned. | M01, SEC-301, FT-DOC-45 | Pending decision |
| DEC-014 | Relation between two documentation structures: (1) the FT-DOC-01..69 / FT-PM-01..05 set, and (2) the numbered tree `00_Project_Management` .. `14_Final_Report_and_Delivery` with `PLAN-xx-nn` skeleton files (175 files created 2026-12-21) | (a) The numbered tree becomes the working structure for all later batches; existing FT-DOC/FT-PM content is cited from it and consolidated when approved; (b) the FT-DOC/FT-PM set stays the only source of truth and the numbered tree stays a skeleton/index layer | (a) if the numbered tree is the wanted structure: it has one place per topic and is easier for a reviewer to navigate. Decide before Batch 4; no duplication of detailed content until decided. | FT-PM-01, FT-PM-02, all later batches | Approved – option (a) (2026-12-21) |
| DEC-013 | Security tool set and scan timing | (a) Gitleaks, Bandit, pip-audit and npm audit per phase exit + OWASP ZAP baseline on localhost at PH-06, PH-09, PH-14; (b) add Semgrep, OSV-Scanner and container scanners now | (a) Fits the Python + Next.js stack with no containers. npm audit is now included because ADR-001 adds a Node toolchain. See `05_SECURITY_ARCHITECTURE.md`, Section 6. | SEC-355..357, PH-04 onward | Pending decision |

## 4. Resolved decisions

| ID | Decision | Date | Approved by |
|---|---|---|---|
| DEC-014 (owner decision) | The numbered documentation tree (`00_Project_Management` .. `14_Final_Report_and_Delivery`) is the working structure for Batch 4 and later batches. Related skeletons are filled from existing FT-DOC / FT-PM content. The FT-DOC / FT-PM documents remain in the repository as reference until each topic is consolidated; both sets must not hold conflicting content. | 2026-12-21 | Project Owner |
| ADR-001 (closes DEC-004) | Final technology stack: Next.js, React.js, TypeScript and CSS frontend; Python, FastAPI backend; SQLite only (single file `FarmTwin.db`) with SQLAlchemy; MQTT + Mosquitto, Paho-MQTT; Three.js, Chart.js, Leaflet; ESP32 Arduino framework; Python + Google Colab for AI training. MongoDB and all other database systems are excluded. Large files (AI images, model artifacts) may be stored as protected files with metadata and references in SQLite. MQTT is not a database. Database rules DBR-01..DBR-10: SQLite only; SQLAlchemy; foreign keys, indexes, constraints, transactions; enable SQLite foreign keys; WAL mode and busy timeout where suitable; controlled migrations; protect database files and backups; retention and archival policy for telemetry; no plain-text passwords; test backup restore and integrity. Detail: `03_System_Architecture/ADR-001-Technology-Stack.md`. | 2026-12-21 | Project Owner |

## 5. Approved baseline constraints (not open)

These items are approved in the project brief. Do not change them without owner approval.

| Ref | Item |
|---|---|
| BAS-01 | Technology stack as listed in Section 3 of the project brief, as updated by ADR-001: frontend is Next.js + React + TypeScript + CSS (not HTML/CSS/JS only); database is SQLite only. |
| BAS-02 | 22 software modules, M01–M22. No new product modules without approval. |
| BAS-03 | 14 implementation phases in the approved order. |
| BAS-04 | Seven initial crops: sugarcane, paddy, groundnut, turmeric, chilli, jowar, tobacco. |
| BAS-05 | Hardware baseline list in Section 4 of the project brief. Ratings stay "to be verified". |
| BAS-06 | Safety rules in Section 4 of the project brief. No automatic chemical spraying. |
| BAS-07 | AI reliability rules in Section 6 of the project brief. |
| BAS-08 | Development constraints: Windows, one developer, 8 GB RAM, Colab for heavy training, simulation first. |
| BAS-09 | Security-by-design: the Universal Software Security Framework V1.0 (SEC-001..SEC-300) plus FarmTwin additions SEC-301..SEC-360 is the mandatory security baseline and a mandatory acceptance requirement (owner addendum, 2026-12-21). Security work is required before, during and after each feature. |
| BAS-10 | Database (ADR-001): SQLite only, single database `FarmTwin.db`; SQLAlchemy ORM; foreign keys, indexes, constraints, transactions; SQLite foreign-key enforcement on; WAL mode where suitable; controlled migrations; protected database files and backups; retention and archival policy for telemetry; no plain-text passwords; tested backup restore and integrity; large files on protected filesystem with metadata in SQLite. |
