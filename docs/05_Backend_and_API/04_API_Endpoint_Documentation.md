# API Endpoint Documentation

| Field | Value |
|---|---|
| Document ID | PLAN-API-04 |
| Title | API Endpoint Documentation |
| Version | 0.1.0 |
| Status | Draft – skeleton for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created from the 05_Backend_and_API structure request |

## 1. Purpose

This file reserves the place for **API Endpoint Documentation** in the `05_Backend_and_API` structure. It is a skeleton. It holds no design content, no test result and no implementation claim.

## 2. Current status

| Item | State |
|---|---|
| Content | Skeleton only – needs writing or consolidation |
| Design approved | No |
| Implemented | No |
| Tested | No |

## 3. Planned content

Write the content for api endpoint documentation with real facts only. Use the ID rules in `00_Project_Management/FT-PM-02_Document_Control_and_Naming_Standard.md`. Do not invent ratings, metrics, dataset facts or test results. Mark open points as `Pending decision`, `To be verified` or link to DEC, ASM, OQ IDs.

## 4. Authoritative related documents

The existing FT documentation set remains the source of truth until the owner approves a merge (DEC-014):

- `03_System_Architecture/FT-DOC-11_Software_Architecture_Document.md`
- `03_System_Architecture/FT-DOC-12_IoT_Communication_Architecture.md`
- `04_Software_Design/FT-DOC-18_Sequence_Diagrams.md`
- `04_Software_Design/FT-DOC-19_Component_Diagram.md`
- `15_Security_and_Privacy/07_API_AND_WEBSOCKET_SECURITY.md`
- FT-DOC-24..25 are planned in Batch 4

## 5. Open items

| Ref | Item |
|---|---|
| DEC-014 | Relation between this numbered tree and the FT-DOC / FT-PM set |

## 6. M07 mutation authorization

The following M07 configuration routes require the `settings:manage` permission: create/update/delete farm boundary, create/update/deactivate farm zone, and create/update sensor position. Viewer and operator roles do not receive this permission and must receive HTTP 403. Read routes remain governed by `dashboard:view` or `history:view`.
