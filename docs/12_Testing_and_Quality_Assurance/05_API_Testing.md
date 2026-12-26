# API Testing

| Field | Value |
|---|---|
| Document ID | PLAN-QA-05 |
| Title | API Testing |
| Version | 0.1.0 |
| Status | Draft – skeleton for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created from the 12_Testing_and_Quality_Assurance structure request |

## 1. Purpose

This file reserves the place for **API Testing** in the `12_Testing_and_Quality_Assurance` structure. It is a skeleton. It holds no design content, no test result and no implementation claim.

## 2. Current status

| Item | State |
|---|---|
| Content | Skeleton only – needs writing or consolidation |
| Design approved | No |
| Implemented | No |
| Tested | No |

## 3. Planned content

Write the content for api testing with real facts only. Use the ID rules in `00_Project_Management/FT-PM-02_Document_Control_and_Naming_Standard.md`. Do not invent ratings, metrics, dataset facts or test results. Mark open points as `Pending decision`, `To be verified` or link to DEC, ASM, OQ IDs.

## 4. Authoritative related documents

The existing FT documentation set remains the source of truth until the owner approves a merge (DEC-014):

- `02_Requirements/FT-DOC-07_Requirements_Specification.md` (TC test groups)
- `15_Security_and_Privacy/15_SECURITY_TEST_PLAN.md` (ST tests)
- `15_Security_and_Privacy/15_SECURITY_TEST_PLAN.md` evidence format
- FT-DOC-49..56 are planned in Batch 7; FT-DOC-64 in Batch 8

## 5. Open items

| Ref | Item |
|---|---|
| DEC-014 | Relation between this numbered tree and the FT-DOC / FT-PM set |

## 6. M07 authorization regression

`backend/tests/security/test_m07_location_security.py` includes a regression case for boundary, zone and sensor-position mutations. Viewer and operator tokens must receive 403 and must not change configuration state. This test complements read-only object-ownership checks and authentication tests.
