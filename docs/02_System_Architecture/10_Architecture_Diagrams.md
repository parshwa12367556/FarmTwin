# Architecture Diagrams

| Field | Value |
|---|---|
| Document ID | PLAN-ARCH-10 |
| Title | Architecture Diagrams |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-09..20, diagrams/README.md (DEC-014) |

## Diagram sources

Diagrams use Mermaid. Sources are in `diagrams/` and each document carries the same diagram inline. **Diagrams are not rendered by a Mermaid tool yet**; preview them in a Mermaid viewer or on GitHub.

| Group | Sources | Files |
|---|---|---|
| System context | FT-DOC-09 Fig-1 | 1 |
| Hardware blocks | FT-DOC-10 Fig-1..2 | 2 |
| Backend components | FT-DOC-11 Fig-1 | 1 |
| IoT communication | FT-DOC-12 Fig-1..3 | 3 |
| Data flows | FT-DOC-15 Fig-1..6 | 6 |
| Use cases | FT-DOC-16 Fig-1 | 1 |
| Activities | FT-DOC-17 Fig-1..7 | 7 |
| Sequences | FT-DOC-18 Fig-1..9 | 9 |
| Component diagram | FT-DOC-19 Fig-1 | 1 |
| Deployment | FT-DOC-20 Fig-1 | 1 |
| Security | SEC-BASE, SEC-TM, SEC-ARCH, SEC-AUTH, SEC-IOT, SEC-IR | 6 |
| Stakeholder context | FT-DOC-06_Stakeholder_Context.mmd | 1 |
| **Total** | | **39** |

## Target diagram subfolders (created, empty except .gitkeep)

`system_architecture`, `use_case`, `data_flow`, `database_erd`, `api_sequence`, `mqtt_communication`, `hardware_circuit`, `firmware_flow`, `digital_twin`, `ai_ml_pipeline`, `security_threat_model`, `deployment`.

Moving the existing `.mmd` files into these subfolders needs path updates in the documents; it is pending as part of the tree consolidation. The index of every source file is `diagrams/README.md`.

## Sources and status

- Source: FT-DOC-09..20, diagrams/README.md. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
