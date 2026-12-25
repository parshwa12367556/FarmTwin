# FarmTwin – Secrets Scan Report

| Field | Value |
|---|---|
| Document ID | SEC-SCANS |
| Title | Secrets Scan Report |
| Version | 1.0.0 |
| Status | Scans run – worktree and Git history clean |
| Date | 2026-12-25 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Created template; no scan run |
| 1.0.0 | 2026-12-25 | Developer | Recorded current Gitleaks worktree and Git-history results. |

## 1. Tool and scope

| Item | Value |
|---|---|
| Tool | Gitleaks 8.30.1 (`.tools/gitleaks.exe`), config `docs/backend/evidence/gitleaks.toml` |
| Worktree command | `./.tools/gitleaks.exe dir . --config docs/backend/evidence/gitleaks.toml --report-format json --report-path docs/backend/evidence/gitleaks_m04_report.json --no-banner` |
| History command | `./.tools/gitleaks.exe git . --config docs/backend/evidence/gitleaks.toml --report-format json --report-path docs/backend/evidence/gitleaks_m04_history_report.json --no-banner` |
| Scope | Repository files, docs, tests, config, scripts and Git history |
| Preconditions | `.env` and database files are in `.gitignore`; `.env.example` holds placeholders only; no `.env` file is tracked |

## 2. Results

| Run ID | Date | Scope | Findings | Report path |
|---|---|---|---|---|
| SECRET-001 | 2026-12-25 | Current worktree | 0 | `docs/backend/evidence/gitleaks_m04_report.json` |
| SECRET-002 | 2026-12-25 | Git history | 0 | `docs/backend/evidence/gitleaks_m04_history_report.json` |

A first worktree run flagged the text `API and schema tests", evidence=...`
in `scripts/security/build_control_register.py` as a generic API key. The
match was a false positive caused by wording. The script text was reworded
and the scan was rerun with 0 findings; no allowlist or suppression was
added.

## 3. Limits

- No frontend bundle, container or deployment artifact exists yet. They must
  be scanned when added (SEC-129).
- Pre-commit hooks and CI secret scanning are not configured yet (SEC-132).
- Runtime logs are not part of this repository scan.

## 4. If a secret is found

1. Do not copy the secret value into this report or chat.
2. Remove it from the file.
3. If it was committed: rotate the secret, then clean history with a reviewed
   tool and re-scan.
4. Record the finding in `17_VULNERABILITY_REGISTER.md` with severity and status.
5. Re-run the scan and attach the new report.
6. If the secret reached a device, broker or token list, revoke it at the source too.

## 5. History

| Date | Change | By |
|---|---|---|
| 2026-12-21 | Template created; no scans run | Developer |
| 2026-12-25 | Recorded Gitleaks worktree and history scans (0 findings) | Developer |
