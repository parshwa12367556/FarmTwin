# FarmTwin – Production Security Acceptance

| Field | Value |
|---|---|
| Document ID | SEC-ACC |
| Title | Production Security Acceptance |
| Version | 0.1.0 |
| Status | Draft – not started |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Created acceptance template; no acceptance performed |

## 1. Current status

**Not started. No acceptance review has happened. No production deployment is authorized or planned.** This document becomes the release gate at PH-14 (Stage D). It states criteria only; every row stays `NOT STARTED` until real evidence exists.

## 2. Stage D checklist

| # | Stage D item | Evidence source | Status |
|---|---|---|---|
| 1 | Complete security control review | Control register, `16_SECURITY_AUDIT_REPORT.md` | NOT STARTED |
| 2 | Full application security testing | ST-API, ST-RATE, ST-UPLOAD reports | NOT STARTED |
| 3 | API security testing | ST-API, ST-AUTH reports | NOT STARTED |
| 4 | Database security review | ST-DB-01..07, `09_DATABASE_AND_DATA_SECURITY.md` | NOT STARTED |
| 5 | MQTT and device security testing | ST-MQTT, ST-REPLAY, ST-FW reports | NOT STARTED |
| 6 | ESP32 firmware review | `08_MQTT_AND_ESP32_SECURITY.md`, ST-FW-04, ST-FW-05 | NOT STARTED |
| 7 | AI security and data integrity review | ST-AI, ST-UPLOAD, `11_AI_AND_ML_SECURITY.md` | NOT STARTED |
| 8 | Digital Twin command and telemetry security review | ST-API-04/06/07, ST-MQTT-08/09, FT-DOC-55 tests | NOT STARTED |
| 9 | Hardware safety verification | ST-ESTOP-01..02, FT-DOC-53 tests, HR-01..HR-12 | NOT STARTED |
| 10 | Dependency and secrets scans | `20_DEPENDENCY_AUDIT_REPORT.md`, `21_SECRETS_SCAN_REPORT.md` | NOT STARTED |
| 11 | Backup restoration verification | ST-BACKUP-01, `19_BACKUP_AND_RECOVERY_SECURITY.md` | NOT STARTED |
| 12 | Final vulnerability remediation | `17_VULNERABILITY_REGISTER.md` | NOT STARTED |
| 13 | Regression testing | ST-REG-01 report | NOT STARTED |
| 14 | Independent security review | Review record in `16_SECURITY_AUDIT_REPORT.md` | NOT STARTED |
| 15 | Production security acceptance review | This document | NOT STARTED |

## 3. Acceptance criteria

| ID | Criterion | Status |
|---|---|---|
| SAC-01 | Every Must control is `VERIFIED PASS`, `NOT APPLICABLE` with reason and approval, or has written approved risk acceptance | NOT STARTED |
| SAC-02 | No open critical or high finding | NOT STARTED |
| SAC-03 | No secret in repo or frontend files; scan report present | NOT STARTED |
| SAC-04 | Auth, role and IDOR tests pass for every role | NOT STARTED |
| SAC-05 | Replay and duplicate protection tests pass | NOT STARTED |
| SAC-06 | MQTT credential, ACL and topic separation tests pass | NOT STARTED |
| SAC-07 | Firmware validation and safety tests pass; E-stop test passed on real hardware | NOT STARTED |
| SAC-08 | Upload and AI security tests pass; no AI path to actuators or chemical prescription | NOT STARTED |
| SAC-09 | Backup restore tested and passed | NOT STARTED |
| SAC-10 | Regression suite passed after final fixes | NOT STARTED |
| SAC-11 | Production security acceptance report signed by owner | NOT STARTED |
| SAC-12 | No production deployment without explicit owner authorization | NOT STARTED |

## 4. Conditions and limits

1. The first release is a local-first demo. There is no cloud or public deployment. If the owner later adds cloud exposure, Stage D repeats for that environment.
2. The 300 baseline controls must be mapped before SAC-01 can be assessed (BLK-01).
3. Open items (hardware ratings, OQ-005..007) must be closed or given written risk acceptance.
4. Automated clean scans do not replace the control review or the hardware safety tests.

## 5. Decision

| Field | Value |
|---|---|
| Acceptance result | NOT ASSESSED |
| Open critical/high findings | 0 recorded (register is empty because no test ran) |
| Approved for production deployment | No |
| Approved for local demo only | Pending review |
| Owner signature | — |
| Date | — |

Do not change this table to "approved" without completed evidence rows above.
