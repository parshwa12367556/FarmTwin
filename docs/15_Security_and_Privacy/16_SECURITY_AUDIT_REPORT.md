# FarmTwin – Security Audit Report

| Field | Value |
|---|---|
| Document ID | SEC-AUDIT |
| Title | Security Audit Report |
| Version | 1.0.0 |
| Status | Module-level audit complete for M01-M04; project-wide review pending |
| Date | 2026-12-25 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Created empty report template |
| 1.0.0 | 2026-12-25 | Developer | Added independent verification results for M01-M04 backend and the 300-control register summary. |

## 1. Current status

A module-level security audit and independent verification were completed for
the implemented backend modules M01 (authentication), M02 (robots/devices),
M03 (dashboard) and M04 (soil monitoring). The full product is not audited:
MQTT, ESP32 firmware, frontend, AI, Digital Twin, payments and production
infrastructure are not implemented or not deployed. No production deployment
is authorized.

## 2. Audit scope and environment

| Item | Value |
|---|---|
| Scope | `backend/` (M01-M04), repository docs, `.env.example`, Git history |
| Commit inspected | `674dda6` on `main` plus working-tree M04/security changes |
| Environment | Windows, Git Bash, Python 3.12, temporary SQLite test databases |
| Tools | Bandit 1.9.4, pip-audit 2.10.1, Gitleaks 8.30.1, pytest 9.0.3 |
| Checklist | `01_UNIVERSAL_SECURITY_CHECKLIST.md` (300 controls) |

## 3. Results

| Area | Result | Evidence |
|---|---|---|
| Focused M04 tests | 23 passed, 0 failed | `backend/tests/api/test_m04_soil_api.py`, `test_m04_soil_performance.py`, `tests/database/test_m04_soil_data_integrity.py`, `tests/security/test_m04_soil_security.py`, `tests/unit/test_m04_soil_unit.py` |
| M01-M04 full regression | 126 passed, 0 failed, 0 skipped, 0 errors | `python -m pytest --tb=short` from `backend/` |
| Static analysis (SAST) | 0 issues (8763 LOC) | `docs/backend/evidence/bandit_m04_report.json` |
| Dependency scan (SCA) | 38 resolved dependencies, 0 vulnerabilities | `docs/backend/evidence/pip_audit_m04_report.json` |
| Secret scan (worktree) | 0 findings | `docs/backend/evidence/gitleaks_m04_report.json` |
| Secret scan (Git history) | 0 findings | `docs/backend/evidence/gitleaks_m04_history_report.json` |
| Manual/independent code review | Complete for M01-M04 | This verification task; findings in `17_VULNERABILITY_REGISTER.md` |
| DAST | Not run | No authorized dynamic test environment |
| Project-wide audit | Not complete | M05+ not implemented; hardware/AI/frontend pending |

## 4. Control review summary

The per-control mapping is in `03_SECURITY_CONTROL_REGISTER.csv`. Status
counts over the 300 baseline controls at 2026-12-25:

| Status | Count |
|---|---:|
| VERIFIED PASS | 114 |
| IMPLEMENTED — NOT VERIFIED | 41 |
| NOT STARTED | 49 |
| NOT APPLICABLE | 96 |

FarmTwin-specific controls SEC-301..SEC-363 remain tracked in
`02_FARMTWIN_SECURITY_REQUIREMENTS.md` and the module security documents. The
register baseline covers SEC-001..SEC-300 only.

## 5. Findings and fixes

| ID | Title | Severity | Status |
|---|---|---|---|
| VUL-001 | Client IP trusted unverified `X-Forwarded-For` header | High | FIXED AND RETESTED |
| VUL-002 | Missing CSP and HSTS response headers | Low | FIXED AND RETESTED |
| VUL-003 | Generic GitHub `SECURITY.md` template had wrong versions and no contact | Low | FIXED AND RETESTED |
| VUL-004 | Universal checklist text missing (BLK-01) prevented control mapping | Medium | FIXED AND RETESTED |

All four findings are closed with evidence in
`17_VULNERABILITY_REGISTER.md`. No open Critical or High finding is recorded
for M01-M04.

## 6. Limits and sign-off

- Automated scans are evidence of known issues only, not proof of absence of
  all defects.
- Several applicable controls are NOT STARTED or IMPLEMENTED — NOT VERIFIED
  (CI gates, DAST, monitoring, retention, backup automation, encryption at
  rest, production TLS). These are listed in the register and block production
  acceptance.
- This is module-level verification, not project-wide security certification.

| Role | Name | Decision | Date |
|---|---|---|---|
| Developer (auditor) | — | M01-M04 module scope verified | 2026-12-25 |
| Project Owner | — | Product-wide acceptance pending | — |
