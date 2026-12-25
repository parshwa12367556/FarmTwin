# FarmTwin – Production Security Acceptance

| Field | Value |
|---|---|
| Document ID | SEC-ACC |
| Title | Production Security Acceptance |
| Version | 1.0.0 |
| Status | Project-wide acceptance pending; M01-M04 backend module scope verified |
| Date | 2026-12-25 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Created acceptance template |
| 1.0.0 | 2026-12-25 | Developer | Recorded M01-M04 module verification; project-wide acceptance remains pending. |

## 1. Current status

**No project-wide production acceptance has happened. No production
deployment is authorized or planned.** The implemented backend modules
M01-M04 passed their module-level security verification on 2026-12-25. M05+
(hardware, MQTT, frontend, AI, Digital Twin) and production infrastructure do
not exist yet, so this document stays open as the release gate.

## 2. Stage D checklist

| # | Stage D item | Evidence source | Status |
|---|---|---|---|
| 1 | Complete security control review | Control register, `16_SECURITY_AUDIT_REPORT.md` | IN PROGRESS – 300 baseline rows mapped for M01-M04 |
| 2 | Full application security testing | Security test suites | IN PROGRESS – M01-M04 tests pass; DAST not run |
| 3 | API security testing | ST-API, ST-AUTH reports | IN PROGRESS – M01-M04 negative security tests pass |
| 4 | Database security review | `09_DATABASE_AND_DATA_SECURITY.md`, `test_m04_soil_data_integrity.py` | IN PROGRESS – SQLite constraints/rollback verified |
| 5 | MQTT and device security testing | ST-MQTT, ST-REPLAY, ST-FW | NOT STARTED – M12 pending |
| 6 | ESP32 firmware review | `08_MQTT_AND_ESP32_SECURITY.md` | NOT STARTED |
| 7 | AI security and data integrity review | `11_AI_AND_ML_SECURITY.md` | NOT STARTED |
| 8 | Digital Twin review | `12_DIGITAL_TWIN_SECURITY.md` | NOT STARTED |
| 9 | Hardware safety verification | `13_HARDWARE_AND_PHYSICAL_SAFETY.md` | NOT STARTED |
| 10 | Dependency and secrets scans | `20_DEPENDENCY_AUDIT_REPORT.md`, `21_SECRETS_SCAN_REPORT.md` | VERIFIED PASS for M01-M04 backend |
| 11 | Backup restoration verification | `19_BACKUP_AND_RECOVERY_SECURITY.md`, `test_backup_restore.py` | VERIFIED PASS (isolated test; manual procedure) |
| 12 | Final vulnerability remediation | `17_VULNERABILITY_REGISTER.md` | IN PROGRESS – 0 open Critical/High; 4 findings closed |
| 13 | Regression testing | Full pytest run | VERIFIED PASS – 126 passed, 0 failed |
| 14 | Independent security review | Verification record | VERIFIED PASS for M01-M04; full product pending |
| 15 | Production security acceptance review | This document | NOT STARTED |

## 3. Acceptance criteria

| ID | Criterion | Status |
|---|---|---|
| SAC-01 | Every Must control is `VERIFIED PASS`, `NOT APPLICABLE` with reason, or has approved risk acceptance | NOT STARTED – 41 IMPLEMENTED — NOT VERIFIED and 49 NOT STARTED in register |
| SAC-02 | No open critical or high finding | PASS for M01-M04 (VUL-001 fixed and retested); full product pending |
| SAC-03 | No secret in repo or frontend files; scan report present | PASS – Gitleaks worktree and history 0 findings |
| SAC-04 | Auth, role and IDOR tests pass for every role | PASS for M01-M04 |
| SAC-05 | Replay and duplicate protection tests pass | PASS for M04 REST ingest; MQTT replay pending M12 |
| SAC-06 | MQTT credential, ACL and topic separation tests pass | NOT STARTED – M12 pending |
| SAC-07 | Firmware validation and safety tests pass | NOT STARTED |
| SAC-08 | Upload and AI security tests pass | NOT STARTED |
| SAC-09 | Backup restore tested and passed | PASS (test database) |
| SAC-10 | Regression suite passed after final fixes | PASS – 126 passed |
| SAC-11 | Production security acceptance report signed by owner | NOT STARTED |
| SAC-12 | No production deployment without explicit owner authorization | PASS – no deployment performed |

## 4. Conditions and limits

1. The first release is a local-first demo. There is no cloud or public
   deployment. If the owner later adds cloud exposure, Stage D repeats.
2. BLK-01 is resolved for the checklist text; incomplete controls remain as
   NOT STARTED or IMPLEMENTED — NOT VERIFIED in the register and must be
   closed or given written risk acceptance before production.
3. Automated clean scans do not replace the control review or hardware safety
   tests.

## 5. Decision

| Field | Value |
|---|---|
| Acceptance result | NOT ASSESSED for production; M01-M04 module scope VERIFIED PASS |
| Open critical/high findings | 0 recorded for M01-M04 |
| Approved for production deployment | No |
| Approved for local demo only | Pending review |
| Owner signature | — |
| Date | — |

Do not change this table to "approved" without completed evidence rows above.
