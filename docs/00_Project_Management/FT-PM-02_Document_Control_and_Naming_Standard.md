# FT-PM-02 – Document Control and Naming Standard

| Field | Value |
|---|---|
| Document ID | FT-PM-02 |
| Title | Document Control and Naming Standard |
| Version | 0.4.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | All FarmTwin documentation |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (Batch 1) |
| 0.2.0 | 2026-12-21 | Developer | Added 15_Security_and_Privacy folder, SEC and ST ID patterns, security file naming and status note |
| 0.3.0 | 2026-12-21 | Developer | Added ADR-nnn ID pattern and ADR file naming rule (ADR-001) |
| 0.4.0 | 2026-12-21 | Developer | Noted the second numbered documentation tree and provisional PLAN-xx-nn IDs (DEC-014) |

## 1. Purpose

This standard defines how FarmTwin documents are named, numbered, versioned, labelled and changed. Every FarmTwin document follows it. The standard keeps cross-references stable across batches.

## 2. Folder structure

```
FarmTwin/docs/
├── 00_Project_Management/
├── 01_Project_Foundation/
├── 02_Requirements/
├── 03_System_Architecture/
├── 04_Software_Design/
├── 05_Hardware_Design/
├── 06_Database_and_API/
├── 07_IoT_and_Firmware/
├── 08_Digital_Twin/
├── 09_AI_and_ML/
├── 10_Security/
├── 11_Testing_and_Validation/
├── 12_Implementation/
├── 13_Deployment_and_User_Guides/
├── 14_Final_Report/
├── 15_Security_and_Privacy/
└── diagrams/
```

Rules:

1. Do not add new top-level folders without approval. `15_Security_and_Privacy/` was added with owner approval (security addendum, 2026-12-21). A second numbered tree (`01_Requirements_and_Analysis/`, `02_System_Architecture/`, `03_UI_UX_Design/`, `04_Database_Design/`, `05_Backend_and_API/`, `06_Frontend_Development/`, `07_IoT_and_Communication/`, `08_Hardware_and_Electronics/`, `09_Firmware_Development/`, `10_Digital_Twin/`, `11_AI_and_Machine_Learning/`, `12_Testing_and_Quality_Assurance/`, `13_Deployment_and_Maintenance/`, `14_Final_Report_and_Delivery/`, diagram subfolders) was added at owner request on 2026-12-21. Its files use the pattern `NN_<Title>.md` or `NN_<Title>.csv` and provisional IDs `PLAN-<AREA>-<nn>`; relation to the FT-DOC set is DEC-014.
2. Source diagrams live in `diagrams/`. A document copies a diagram inline with a caption and points to the source file.
3. Empty folders hold a `.gitkeep` file until content is added.

## 3. File naming

Pattern: `FT-<TYPE>-<NN>_<Title>.md`

- `FT-DOC-NN` – deliverable from the approved 69-document list. `NN` matches the deliverable number. Do not renumber.
- `FT-PM-NN` – management document in `00_Project_Management/`.
- Title: PascalCase words joined by underscores, no spaces, no version in the filename.
- Example: `FT-DOC-13_Digital_Twin_Architecture.md`.
- Exception for the security set: files in `15_Security_and_Privacy/` use the approved addendum names `NN_<TITLE>.md` (for example `04_THREAT_MODEL.md`). The control register is `03_SECURITY_CONTROL_REGISTER.csv`. These files do not take `FT-DOC-NN` IDs.
- Exception for architecture decision records: `ADR-<NNN>-<Title-With-Hyphens>.md` (for example `ADR-001-Technology-Stack.md`) in `03_System_Architecture/`. These files do not take `FT-DOC-NN` IDs and their version starts at 1.0.0 when approved.

## 4. Identifier scheme

| Entity | Pattern | Example |
|---|---|---|
| Document | `FT-DOC-NN` / `FT-PM-NN` | FT-DOC-06 |
| Module | `M01`..`M22` | M08 |
| Phase | `PH-01`..`PH-14` | PH-09 |
| Objective | `OBJ-nn` | OBJ-04 |
| Stakeholder | `STK-nn` | STK-03 |
| Stakeholder requirement | `SR-nn` | SR-07 |
| Functional requirement | `FR-Mxx-nn` | FR-M04-03 |
| Non-functional requirement | `NFR-<CAT>-nn` | NFR-SEC-02 |
| Hardware requirement | `HR-nn` | HR-08 |
| Test case | `TC-<AREA>-nn` | TC-API-05 |
| Decision (open or resolved) | `DEC-nnn` | DEC-002 |
| Architecture decision record | `ADR-nnn` | ADR-001 |
| Assumption | `ASM-nnn` | ASM-004 |
| Open question | `OQ-nnn` | OQ-003 |
| Risk | `RSK-nnn` | RSK-001 |
| Security control (baseline) | `SEC-001`..`SEC-300` | SEC-047 |
| Security control (FarmTwin additions) | `SEC-301`..`SEC-360` | SEC-312 |
| Security test | `ST-<AREA>-nn` | ST-MQTT-04 |

Security baseline IDs are fixed by the uploaded checklist. Never renumber, merge or rewrite them. FarmTwin additions start at SEC-301.

`<CAT>` for NFR: `PERF`, `SEC`, `REL`, `USE`, `MAINT`, `COMP`, `DATA`.

IDs are never reused. A deleted item keeps its ID and is marked `Withdrawn`.

## 5. Crop codes

| Crop | Code |
|---|---|
| Sugarcane | CR-SC |
| Paddy (Rice) | CR-PD |
| Groundnut | CR-GN |
| Turmeric | CR-TU |
| Chilli | CR-CH |
| Jowar | CR-JW |
| Tobacco | CR-TB |

## 6. Document header

Every document starts with:

| Field | Value |
|---|---|
| Document ID | FT-DOC-NN |
| Title | Document title |
| Version | Semantic version |
| Status | Draft – for review / For approval / Approved / Superseded |
| Date | Last change date (YYYY-MM-DD) |
| Owner | Individual Developer (Project Owner) |

Then a **Revision history** table with version, date, author and change.

## 7. Versioning

Pattern: `MAJOR.MINOR.PATCH`.

- `PATCH` – wording, spelling, formatting fix with no meaning change.
- `MINOR` – content added within the approved scope.
- `MAJOR` – approved change to baseline content (scope, stack, architecture).

Draft documents start at `0.1.0`. A baseline approved by the project owner becomes `1.0.0`.

## 8. Item labels

Every requirement, design item, feature and test uses one of these labels. A documented item is **never** labelled `Implemented` or `Tested` without recorded evidence.

| Label | Meaning |
|---|---|
| Approved baseline | The project owner approved this item in the project brief. |
| Proposed design | A design that the team proposes and the owner has not approved yet. |
| Assumption | A statement taken as true without proof. It needs later validation. |
| Pending decision | A choice is open. See the decision register. |
| To be verified | A claim or value that needs a check, test or source. |
| Implemented | Code exists in the repository and runs. |
| Tested | A named test case passed and the evidence is in the test evidence register. |

Rules:

1. One item can carry `Implemented` only with a repository path.
2. One item can carry `Tested` only with a test case ID and an evidence record (FT-DOC-64, Batch 8).
3. `Implemented` does not imply `Tested`.
4. At documentation stage, no item is `Implemented` or `Tested`.
5. The security control register does not use these labels. It uses only the eight control statuses in `15_Security_and_Privacy/00_SECURITY_FRAMEWORK_BASELINE.md`, Section 4. The same evidence rule applies: no `VERIFIED PASS` without recorded test evidence.

## 9. Table conventions

- Each table has one header row.
- Requirement tables contain: ID, Statement, Priority, Label, Source, Test refs.
- Priority uses MoSCoW: `Must`, `Should`, `Could`, `Won't` (this release).
- Unknown values are written as `TBD` with a reference to an OQ or DEC entry. Do not fill unknown values with guesses.

## 10. Diagrams

- Diagrams use Mermaid where possible. Diagram types: flowchart, sequenceDiagram, erDiagram, classDiagram, stateDiagram-v2.
- Every diagram has a caption: `Figure <DocID>-<n>: <title>`.
- A diagram must match the text. If the text changes, update the diagram in the same edit.
- Complex hardware wiring diagrams are described as tables and plans in Batch 5. Do not show unvalidated wiring as final.

## 11. Traceability

Every requirement must trace in both directions:

```
OBJ -> SR -> FR / NFR -> Module (Mxx) -> Phase (PH-xx) -> Task -> Test (TC-xxx) -> Evidence
```

- FT-DOC-06 holds SR items.
- FT-DOC-07 (Batch 2) holds FR and NFR items.
- FT-DOC-59 (Batch 8) holds task IDs.
- FT-DOC-64 (Batch 8) holds the evidence.

A requirement without a test is a gap. A test without a requirement is scope creep.

## 12. Change control

1. The developer proposes the change and records it in the revision history.
2. A change to an approved baseline item needs the project owner's approval.
3. A technical choice that is not settled is added to FT-PM-03 with status `Pending decision`. It stays open until the owner approves an option.
4. A statement taken as true without proof is added to FT-PM-04.
5. Do not silently change an ID or a baseline value.

## 13. Terminology rule

Use the terms in FT-PM-05. Do not use two terms for one concept. Common traps:

- "measured" vs "simulated" – always name the data source.
- "command issued" vs "acknowledged" – never write "done" until the device confirms.
- "AI suggestion" vs "agronomic diagnosis" – never write "diagnosis".
