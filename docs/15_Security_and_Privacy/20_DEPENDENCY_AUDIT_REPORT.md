# FarmTwin – Dependency Audit Report

| Field | Value |
|---|---|
| Document ID | SEC-DEP |
| Title | Dependency Audit Report |
| Version | 0.1.0 |
| Status | Draft – not started |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Created empty report template; no scan has been run |

## 1. Current status

**No dependency scan has run.** `requirements.txt` is currently empty, the Next.js `package.json` does not exist yet, and no tools are installed. This report holds no results. Values are added only from real scan output with date, tool version and evidence path.

## 2. Tools and scope (planned)

| Tool | Target | Command form (planned) | Gate |
|---|---|---|---|
| pip-audit | `backend/requirements.txt`, `ai_service/requirements.txt` | `pip-audit -r <requirements file>` | G-02 onward, each phase exit |
| npm audit | `frontend/package.json` and lockfile | `npm audit --json` in `frontend/` | G-02 onward, each phase exit |
| Manual review | New packages and licence | Check need, licence, maintenance, size | When adding a package |

Tool list and reasons are in `05_SECURITY_ARCHITECTURE.md`, Section 6 (DEC-013 pending). Automated output is evidence of known issues only, not proof that no vulnerability exists.

## 3. Results – none yet

| Run ID | Date | Gate | Tool and version | Target | Packages checked | Findings by severity | Report path |
|---|---|---|---|---|---|---|---|
| — | — | — | Not run | — | 0 | — | — |

## 4. Finding triage

| Field | Rule |
|---|---|
| Finding ID | Next `VUL-nnn` in `17_VULNERABILITY_REGISTER.md` |
| Severity | Tool severity; note CVSS if given |
| Reachability | Is the affected function used by FarmTwin in the local stack? |
| Action | Upgrade, patch, replace, accept with reason, or reject as not reachable |
| Retest | Re-run the tool after the fix; record the retest report path |
| Closure | Only with retest evidence |

Policy: no unresolved known critical or high vulnerability in a package that is reachable at release (SAC-02).

## 5. History

| Date | Change | By |
|---|---|---|
| 2026-12-21 | Template created; no scans run | Developer |
