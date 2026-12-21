# FarmTwin – Secrets Scan Report

| Field | Value |
|---|---|
| Document ID | SEC-SCANS |
| Title | Secrets Scan Report |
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

**No secrets scan has run.** No code exists and `.gitignore` is still empty. This report holds no results and no clean-scan claim. Results are added only from real tool output, with tool version, scope, date and report path.

## 2. Tool and scope (planned)

| Item | Plan |
|---|---|
| Tool | Gitleaks (selected in `05_SECURITY_ARCHITECTURE.md`, Section 6; DEC-013 pending) |
| Scope | Repository files and full git history, including `docs/` and future code folders |
| Command form (planned) | `gitleaks detect --source . --report-format json --report-path <evidence path>` |
| When | Before each phase exit, before demo, before release, and after any suspected leak |
| Static code analysis | Bandit for Python code runs alongside; findings go to `17_VULNERABILITY_REGISTER.md` |

## 3. Preconditions before the first scan (actions, not done yet)

1. Add secret and data patterns to `.gitignore`: `.env`, `.env.*`, `*.db`, `*.db-wal`, `*.db-shm`, backup folders, broker password file, device config files, model folders, upload folders.
2. Confirm no secret is in `README.md`, docs, test files or comments.
3. Make sure `.env` files exist only locally and are never staged.

## 4. Results – none yet

| Run ID | Date | Gate | Tool and version | Scope | Findings | Report path |
|---|---|---|---|---|---|---|
| — | — | — | Not run | — | — | — |

## 5. If a secret is found

1. Do not copy the secret value into this report or chat.
2. Remove it from the file.
3. If it was committed: rotate the secret (SEC-SECRET §4), then clean history with a reviewed tool such as git filter-repo, and re-scan.
4. Record the finding in `17_VULNERABILITY_REGISTER.md` with severity and status.
5. Re-run the scan and attach the new report.
6. If the secret reached a device, broker or token list, revoke it at the source too.

## 6. History

| Date | Change | By |
|---|---|---|
| 2026-12-21 | Template created; no scans run | Developer |
