# Update and Maintenance

| Field | Value |
|---|---|
| Document ID | PLAN-DEP-10 |
| Title | Update and Maintenance |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-20, ADR-001 (DEC-014) |

## Update and rollback plan

| Item | Update method | Rollback |
|---|---|---|
| Backend or AI code | Replace files from a known commit and restart | Keep previous version or commit; restore if needed |
| Frontend | Rebuild Next.js app from a known commit and restart or redeploy export | Re-serve the previous build |
| Database schema | Tracked migrations (DBR-06); take a copy before migration | Restore the pre-migration copy; verify with integrity check |
| Model version | Copy file, register name/version/checksum, switch active version | Switch back to previous registered version |
| Knowledge base | Versioned folder; activate after check | Keep previous folder |
| Firmware | USB re-flash with actuators isolated (no OTA in scope, EXC-13) | Re-flash previous build |
| Secrets | Rotate per `15_Security_and_Privacy/10_SECRETS_AND_DEPENDENCY_MANAGEMENT.md` | Old secret removed after verification |

## Rules

- Dependency security updates are applied with tests, not blind mass upgrades before demo (SEC-356, SEC-357).
- Stage E checks after deployment: monitoring, dependency updates, credential rotation, restore tests, regression.
- No production deployment without owner authorization (SAC-12).

## Sources and status

- Source: FT-DOC-20, ADR-001. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
