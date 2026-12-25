# FarmTwin – Dependency Audit Report

| Field | Value |
|---|---|
| Document ID | SEC-DEP |
| Title | Dependency Audit Report |
| Version | 1.0.0 |
| Status | Scan run – M01-M04 backend |
| Date | 2026-12-25 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Created template; no scan run |
| 1.0.0 | 2026-12-25 | Developer | Recorded real Bandit and pip-audit results for the pinned backend dependency set. |

## 1. Tools and scope

| Tool | Version | Target | Command |
|---|---|---|---|
| pip-audit | 2.10.1 | `requirements.txt` (direct and transitive resolution) | `cd backend && python -m pip_audit -r ../requirements.txt --timeout 5 --progress-spinner off -f json -o ../docs/backend/evidence/pip_audit_m04_report.json` |
| Bandit | 1.9.4 | `backend/app` | `cd backend && python -m bandit -r app -f json -o ../docs/backend/evidence/bandit_m04_report.json` |

Python: 3.12.10. `requirements.txt` contains 14 pinned direct dependencies
(FastAPI, Starlette, Uvicorn, SQLAlchemy, Alembic, Pydantic, pydantic-settings,
argon2-cffi, PyJWT, pyotp, cryptography, email-validator, httpx, pytest). No
unused package review or hash lockfile has been completed yet.

## 2. Results

| Run ID | Date | Tool and version | Target | Packages checked | Findings by severity | Report path |
|---|---|---|---|---|---|---|
| DEP-001 | 2026-12-25 | pip-audit 2.10.1 | `requirements.txt` | 38 resolved (14 pinned direct + transitive) | 0 | `docs/backend/evidence/pip_audit_m04_report.json` |
| SAST-001 | 2026-12-25 | Bandit 1.9.4 | `backend/app` | 8763 LOC | 0 | `docs/backend/evidence/bandit_m04_report.json` |

No known vulnerable or unsupported package was found in this run. No
dependency was added or removed.

## 3. Triage and limits

- Automated results cover known advisories and static patterns only.
- Transitive dependencies are resolved by pip-audit without `--no-deps`.
- No SBOM or hash-pinned lockfile exists yet (control register SEC-178,
  SEC-180 NOT STARTED).
- The frontend and firmware dependency sets do not exist yet; they must be
  scanned when those modules are added.

## 4. History

| Date | Change | By |
|---|---|---|
| 2026-12-21 | Template created; no scans run | Developer |
| 2026-12-25 | Recorded pip-audit (38 dependencies, 0 vulnerabilities) and Bandit (0 issues) results | Developer |
