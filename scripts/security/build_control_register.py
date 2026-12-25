"""Build SECURITY_CONTROL_REGISTER.csv for SEC-001..SEC-300.

Parses the verbatim checklist in docs/15_Security_and_Privacy/01_UNIVERSAL_SECURITY_CHECKLIST.md
and applies the documented applicability and evidence mapping for the current
FarmTwin backend scope (M01-M05). Run from the repository root:

    python scripts/security/build_control_register.py
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHECKLIST = ROOT / "docs/15_Security_and_Privacy/01_UNIVERSAL_SECURITY_CHECKLIST.md"
REGISTER = ROOT / "docs/15_Security_and_Privacy/03_SECURITY_CONTROL_REGISTER.csv"
DATE = "2026-12-25"

COLUMNS = [
    "Control_ID", "Original_Category", "Original_Requirement",
    "FarmTwin_Applicability", "Applicability_Reason", "Priority",
    "Related_Module", "Implementation_Requirement", "Source_File",
    "Test_ID", "Verification_Method", "Evidence_Reference", "Status",
    "Risk", "Reviewer", "Last_Verified_Date", "Remarks",
]

BACKEND_SEC = "backend/tests/security/test_security.py; backend/tests/security/test_m05_environment_security.py; backend/tests/security/test_m04_soil_security.py; backend/tests/security/test_m03_dashboard_security.py; backend/tests/security/test_security_headers_and_proxy.py"
BACKEND_API = "backend/tests/api/test_m05_environment_api.py; backend/tests/api/test_m04_soil_api.py; backend/tests/api/test_m03_dashboard_api.py"
BACKEND_DB = "backend/tests/database/test_m05_environment_data_integrity.py; backend/tests/database/test_m04_soil_data_integrity.py; backend/tests/database/test_m03_dashboard_data_integrity.py; backend/tests/database/test_backup_restore.py"
BACKEND_PERF = "backend/tests/api/test_m05_environment_performance.py; backend/tests/api/test_m04_soil_performance.py; backend/tests/api/test_m03_dashboard_performance.py"
SCANS = "docs/backend/evidence/bandit_m05_report.json; docs/backend/evidence/pip_audit_m05_report.json; docs/backend/evidence/gitleaks_m05_report.json; docs/backend/evidence/gitleaks_m05_history_report.json"
SEC_DOCS = "docs/15_Security_and_Privacy/00_SECURITY_FRAMEWORK_BASELINE.md; docs/15_Security_and_Privacy/04_THREAT_MODEL.md; docs/15_Security_and_Privacy/05_SECURITY_ARCHITECTURE.md"
M01_SEC = "docs/backend/M01_Security_Controls.md"
M02_SEC = "docs/backend/M02_Security_Controls.md"
M03_SEC = "docs/backend/M03_Security_Controls.md"
M04_SEC = "docs/backend/M04_Security_Controls.md"
M05_SEC = "docs/backend/M05_Security_Controls.md"

# Category defaults: category number -> field values.
CATS = {
    1: dict(app="Applicable", reason="Applies to all backend modules.", priority="Must", module="ALL", impl="Security-by-design controls and maintained security documentation.", source="docs/15_Security_and_Privacy/", test="Manual document and code review", method="Review", evidence=SEC_DOCS, status="IMPLEMENTED — NOT VERIFIED", risk="Documentation can become stale.", remark="Security documentation exists; formal periodic review is pending."),
    2: dict(app="Applicable", reason="M01 authentication and session services.", priority="Must", module="M01", impl="Server-side auth, Argon2id, lockout, reset tokens, MFA, re-auth.", source="backend/app/core/security.py; backend/app/services/auth_service.py", test="test_security.py; M01 auth API tests", method="Automated security tests", evidence=M01_SEC, status="VERIFIED PASS", risk="No open high risk.", remark="M01 tests pass."),
    3: dict(app="Applicable", reason="RBAC and object scope on all protected routes.", priority="Must", module="ALL", impl="Backend permission guard, role checks and object ownership scope.", source="backend/app/permissions/dependencies.py; backend/app/services/device_service.py", test=BACKEND_SEC, method="Automated authorization tests", evidence=M01_SEC + "; " + M02_SEC + "; " + M03_SEC + "; " + M04_SEC + "; " + M05_SEC, status="VERIFIED PASS", risk="No open high risk.", remark="Deny-by-default verified."),
    4: dict(app="Applicable", reason="M01 bearer tokens and server-side sessions.", priority="Must", module="M01", impl="Short-lived JWT, server-side session keys, refresh rotation and revocation.", source="backend/app/core/security.py; backend/app/services/session_service.py", test="backend/tests/security/test_security.py; backend/tests/api/test_m01_auth.py", method="Automated tests", evidence=M01_SEC, status="VERIFIED PASS", risk="No open high risk.", remark="JWT claims and session tests pass."),
    5: dict(app="Applicable", reason="All API inputs are validated on the server.", priority="Must", module="ALL", impl="Strict Pydantic schemas, extra fields forbidden, bounds and parameterized SQL.", source="backend/app/schemas/; backend/app/repositories/", test=BACKEND_API, method="Automated schema tests", evidence=M01_SEC + "; " + M04_SEC + "; " + M05_SEC, status="VERIFIED PASS", risk="No open high risk.", remark="Validated by negative API tests."),
    6: dict(app="Not Applicable", reason="No frontend code in repository; frontend module not implemented.", priority="Should", module="Frontend", impl="Frontend controls apply when frontend is implemented.", source="—", test="—", method="—", evidence="—", status="NOT APPLICABLE", risk="None in current backend scope.", remark="Applies to future frontend module."),
    7: dict(app="Applicable", reason="M01-M05 HTTP API endpoints.", priority="Must", module="ALL", impl="Endpoint inventory, rate limits, body limits, CORS, trusted hosts, fail-closed checks.", source="backend/app/main.py; backend/app/core/rate_limit.py", test=BACKEND_SEC, method="Automated endpoint security tests", evidence=M03_SEC + "; " + M04_SEC + "; " + M05_SEC, status="VERIFIED PASS", risk="Rate limits are in-process.", remark="Shared M01-M05 middleware and route limits."),
    8: dict(app="Not Applicable", reason="GraphQL and webhooks are not used; WebSocket is not implemented.", priority="Should", module="M12", impl="Controls apply when GraphQL/WebSocket/webhooks exist.", source="—", test="—", method="—", evidence="—", status="NOT APPLICABLE", risk="None in current scope.", remark="WebSocket planned in M12."),
    9: dict(app="Not Applicable", reason="No file upload/storage implemented in current backend scope (planned M11).", priority="Must", module="M11", impl="File controls apply when upload is implemented.", source="—", test="—", method="—", evidence="—", status="NOT APPLICABLE", risk="None in current scope.", remark="Applies to future AI upload module."),
    10: dict(app="Not Applicable", reason="SQLite local file database; no database server account or network exposure.", priority="Must", module="ALL", impl="SQLite constraints, transactions and scoping are covered by specific controls.", source="backend/app/database/session.py", test=BACKEND_DB, method="Automated integrity tests", evidence=SEC_DOCS, status="NOT APPLICABLE", risk="Local database file protection depends on OS accounts.", remark="See SEC-115..SEC-120 for applicable database controls."),
    11: dict(app="Applicable", reason="Secrets are environment-based and server-side.", priority="Must", module="ALL", impl="No hardcoded secrets; .env ignored; .env.example placeholders; Gitleaks scans.", source=".gitignore; .env.example; backend/app/core/config.py", test="Gitleaks worktree and history scans; Bandit", method="Automated scans and inspection", evidence=SCANS, status="VERIFIED PASS", risk="Automated scans are evidence, not proof.", remark="Gitleaks 0 findings; gitleaks.toml config used."),
    12: dict(app="Applicable", reason="Password hashing, JWT, MFA secret encryption and token hashing.", priority="Must", module="M01, M02", impl="Argon2id, PyJWT HS256, Fernet/HKDF, SHA-256 token hashes, secrets module, constant-time compare.", source="backend/app/core/security.py; backend/app/core/device_security.py", test="backend/tests/security/test_security.py; backend/tests/unit/test_core_security.py", method="Automated tests and code review", evidence=M01_SEC, status="VERIFIED PASS", risk="Local SQLite file is not encrypted at rest; production TLS pending.", remark="Established libraries only; no custom cipher."),
    13: dict(app="Applicable", reason="Backend business rules and state changes.", priority="Must", module="M01-M05", impl="Backend validation, role checks, replay prevention, transactions and concurrency tests.", source="backend/app/services/", test=BACKEND_API + "; " + BACKEND_DB + "; " + BACKEND_PERF, method="Automated tests", evidence=M04_SEC + "; " + M05_SEC, status="VERIFIED PASS", risk="Reward/pricing logic absent; no client-side price manipulation path.", remark="Validated in M01-M05 tests."),
    14: dict(app="Not Applicable", reason="FarmTwin has no payment or financial features.", priority="—", module="—", impl="—", source="—", test="—", method="—", evidence="—", status="NOT APPLICABLE", risk="None.", remark="No purchases, subscriptions, refunds or invoices in scope."),
    15: dict(app="Applicable", reason="Pinned Python dependency set.", priority="Must", module="ALL", impl="Pinned requirements, Bandit, pip-audit (including transitive), provenance review.", source="requirements.txt", test="Bandit and pip-audit scans", method="Automated SCA and SAST", evidence=SCANS, status="VERIFIED PASS", risk="No lockfile hashes or SBOM yet.", remark="Full pip-audit resolved 38 dependencies, 0 vulnerabilities."),
    16: dict(app="Applicable", reason="Repository is hosted on GitHub.", priority="Must", module="ALL", impl="Repository and pipeline security controls.", source=".github/ (not present)", test="Manual repository settings review", method="Configuration review", evidence="Git status; remote origin", status="NOT STARTED", risk="No mandatory automated security checks in CI; branch protection must be configured.", remark="No GitHub Actions workflow in repository."),
    17: dict(app="Not Applicable", reason="M11/M21 AI modules are not implemented in current backend scope.", priority="Must", module="M11, M21", impl="AI security controls apply when AI features are built.", source="—", test="—", method="—", evidence="—", status="NOT APPLICABLE", risk="None in current scope.", remark="AI security design exists in 11_AI_AND_ML_SECURITY.md."),
    18: dict(app="Not Applicable", reason="No mobile or desktop application in current project scope.", priority="—", module="—", impl="—", source="—", test="—", method="—", evidence="—", status="NOT APPLICABLE", risk="None.", remark="Web/ESP32 project."),
    19: dict(app="Applicable", reason="Local-first demo; production infrastructure not deployed.", priority="Must", module="ALL", impl="Production HTTPS/TLS, DNS, network and monitoring controls.", source="docs/13_Deployment_and_Maintenance/", test="Deployment checklist", method="Configuration review", evidence="—", status="NOT STARTED", risk="No production deployment exists; controls must be completed before any production use.", remark="App sets HSTS in production; deployment controls pending."),
    20: dict(app="Applicable", reason="Shared API error handling and logging.", priority="Must", module="ALL", impl="Centralized exception handlers, generic errors, request IDs, redacting logs.", source="backend/app/main.py; backend/app/core/logging.py", test="backend/tests/security/test_security.py", method="Automated tests and code review", evidence=M01_SEC, status="VERIFIED PASS", risk="Detailed diagnostics are written to stderr, not a central protected store.", remark="No stack trace, SQL or secret exposure in tests."),
    21: dict(app="Applicable", reason="M01-M05 audit events and security logging.", priority="Must", module="ALL", impl="Auth audit table, security events, rate limits and lockout.", source="backend/app/services/audit_service.py; backend/app/models/audit.py", test="backend/tests/security/test_security.py; backend/tests/security/test_m05_environment_security.py; backend/tests/security/test_m04_soil_security.py", method="Automated audit tests", evidence=M01_SEC + "; " + M04_SEC + "; " + M05_SEC, status="VERIFIED PASS", risk="No central monitoring/alerting or log retention policy.", remark="Audit events recorded for auth, role, admin, M04 and M05 events."),
    22: dict(app="Applicable", reason="M01 stores account identity data only.", priority="Must", module="M01", impl="Minimal personal data, privacy docs, no third-party SDKs, admin deactivation.", source="backend/app/models/user.py; docs/15_Security_and_Privacy/14_PRIVACY_AND_DATA_PROTECTION.md", test="Manual document review", method="Review", evidence="docs/15_Security_and_Privacy/14_PRIVACY_AND_DATA_PROTECTION.md", status="IMPLEMENTED — NOT VERIFIED", risk="No automated retention or self-service deletion.", remark="Local demo; no marketing or tracking."),
    23: dict(app="Applicable", reason="SQLite database backup and restore procedure exists.", priority="Must", module="ALL", impl="Backup/restore procedure, isolated restore test and ownership controls.", source="backend/app/database/; docs/backend/M01_Backup_Restore_Procedure.md", test="backend/tests/database/test_backup_restore.py", method="Automated restore test and procedure review", evidence="docs/backend/M01_Backup_Restore_Procedure.md; " + BACKEND_DB, status="IMPLEMENTED — NOT VERIFIED", risk="Backups are manual and unencrypted.", remark="Restore test passes; automation, encryption and retention pending."),
    24: dict(app="Applicable", reason="Incident response and vulnerability management process.", priority="Must", module="ALL", impl="Incident plan, vulnerability register and disclosure policy.", source="docs/15_Security_and_Privacy/18_SECURITY_INCIDENT_RESPONSE.md; SECURITY.md", test="Manual review", method="Document review", evidence="docs/15_Security_and_Privacy/18_SECURITY_INCIDENT_RESPONSE.md; SECURITY.md; docs/15_Security_and_Privacy/17_VULNERABILITY_REGISTER.md", status="IMPLEMENTED — NOT VERIFIED", risk="Plans have not been exercised; patch deadlines not defined.", remark="Register updated with real scan evidence."),
    25: dict(app="Applicable", reason="Automated security testing and acceptance gates.", priority="Must", module="ALL", impl="SAST, SCA, secret scanning, auth/authz tests, regression suite and independent review.", source="backend/tests/; docs/backend/evidence/", test=BACKEND_SEC + "; " + BACKEND_DB + "; " + BACKEND_PERF, method="Automated tests and scans", evidence=SCANS + "; docs/backend/M04_Test_Results.md; docs/backend/M05_Test_Results.md", status="VERIFIED PASS", risk="DAST not run; deployment gate not automated in CI.", remark="Bandit 0, pip-audit 0 (38 deps), Gitleaks 0; 148 tests pass."),
}


def expand(spec: str) -> list[str]:
    ids: list[str] = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            start, end = part.split("-")
            ids.extend(f"SEC-{n:03d}" for n in range(int(start), int(end) + 1))
        else:
            ids.append(f"SEC-{int(part):03d}")
    return ids


OVERRIDES: dict[str, dict[str, str]] = {}


def ov(spec: str, **fields: str) -> None:
    for control_id in expand(spec):
        OVERRIDES.setdefault(control_id, {}).update(fields)


# Category 1: architecture
ov("1-6,11-12", status="IMPLEMENTED — NOT VERIFIED")
ov("7-9", status="VERIFIED PASS", evidence=BACKEND_SEC + "; " + M01_SEC)
ov("10", status="NOT STARTED", remark="Single local development/test environment; staging/production separation not set up.")
# Category 2: authentication
ov("17", status="IMPLEMENTED — NOT VERIFIED", remark="Strength policy enforced and tested; compromised-password screening not implemented.")
ov("18", app="Not Applicable", reason="No email delivery in the approved backend scope.", status="NOT APPLICABLE", remark="No email verification flow exists.")
ov("22", remark="MFA enroll/verify tested; enforcement is set by FT_MFA_REQUIRED_ROLES.")
# Category 3: authorization
ov("30", status="VERIFIED PASS", remark="Response schemas hide secrets, hashes, tokens and internal fields; tested.")
ov("36", status="IMPLEMENTED — NOT VERIFIED", remark="Permission changes are audited; periodic access review is a manual process.")
# Category 4: session and token
ov("46", app="Not Applicable", reason="No frontend implementation; backend returns tokens in JSON only.", status="NOT APPLICABLE", remark="No browser localStorage code exists.")
ov("47", app="Not Applicable", reason="No authentication cookies are used; bearer tokens only.", status="NOT APPLICABLE", remark="No cookie-based session in backend.")
# Category 5: input validation
ov("54", app="Not Applicable", reason="No NoSQL datastore is used.", status="NOT APPLICABLE")
ov("55", app="Not Applicable", reason="No operating-system command execution from user input.", status="NOT APPLICABLE")
ov("56", app="Not Applicable", reason="No server-side template engine is used.", status="NOT APPLICABLE")
ov("57", app="Not Applicable", reason="No LDAP or XML processing.", status="NOT APPLICABLE")
ov("58", status="VERIFIED PASS", remark="Pydantic extra=forbid and explicit field mapping prevent mass assignment.")
ov("59", app="Not Applicable", reason="No pickled or dynamically evaluated user data.", status="NOT APPLICABLE")
ov("60", status="IMPLEMENTED — NOT VERIFIED", remark="Path IDs are validated and unknown IDs return 404; dedicated CRLF/parameter-pollution tests not present.")
# Category 6: frontend/browser
ov("66", app="Not Applicable", reason="Bearer tokens are sent by the client; no cookie-authenticated browser session.", status="NOT APPLICABLE")
ov("67", status="VERIFIED PASS", app="Applicable", reason="API middleware sets a restrictive Content-Security-Policy header.", test="backend/tests/security/test_security_headers_and_proxy.py", evidence=M01_SEC, remark="CSP default-src 'none'; frame-ancestors 'none' on /api/ responses.")
ov("68", status="VERIFIED PASS", app="Applicable", reason="CSP frame-ancestors and X-Frame-Options prevent clickjacking.", test="backend/tests/security/test_security_headers_and_proxy.py", evidence=M01_SEC, remark="frame-ancestors 'none' and X-Frame-Options: DENY verified.")
ov("69", status="VERIFIED PASS", app="Applicable", reason="Security headers include CSP, COOP, Referrer-Policy, nosniff and HSTS for HTTPS/production.", test="backend/tests/security/test_security_headers_and_proxy.py", evidence=M01_SEC, remark="HSTS sent over HTTPS or environment=production.")
# Category 7: API
ov("77", status="NOT STARTED", remark="Server/connection timeout values are deployment settings; not configured in repository.")
ov("78", status="VERIFIED PASS", remark="Body limits tested for Content-Length and chunked bodies; 413 response.")
ov("80", app="Not Applicable", reason="No outbound URL fetching or user-controlled network targets.", status="NOT APPLICABLE")
ov("81", status="IMPLEMENTED — NOT VERIFIED", remark="TrustedHostVerified tested; request-smuggling limits depend on the server/proxy deployment.")
ov("82", app="Not Applicable", reason="Only documented /api/v1 endpoints exist; no internal or deprecated versions.", status="NOT APPLICABLE")
# Category 8: GraphQL/WebSocket/integration
ov("85-88", app="Not Applicable", reason="GraphQL is not used.", status="NOT APPLICABLE")
ov("89-92", app="Applicable (future M12)", reason="WebSocket live updates are planned in M12; not implemented yet.", status="NOT STARTED", remark="M12 pending.")
ov("93-96", app="Not Applicable", reason="No webhooks or third-party API calls in current scope.", status="NOT APPLICABLE")
# Category 10: database
ov("109-114", app="Not Applicable", reason="SQLite local file database; no network exposure, database accounts or RLS.", status="NOT APPLICABLE")
ov("115", status="VERIFIED PASS")
ov("116", app="Applicable", reason="Local SQLite storage of account and telemetry data.", status="NOT STARTED", remark="SQLite file is not encrypted at rest; local demo exception only.")
ov("117-119", status="VERIFIED PASS")
ov("120", app="Applicable", reason="Database credentials absent; backup and migration files must stay protected.", status="IMPLEMENTED — NOT VERIFIED", remark="Backup procedure exists and restore tested; file access control is OS-level.")
# Category 11: secrets
ov("129", status="IMPLEMENTED — NOT VERIFIED", remark="No frontend bundles; runtime logs not separately scanned.")
ov("130-131", app="Applicable", reason="Environment-based secret with rotation and revocation support.", status="IMPLEMENTED — NOT VERIFIED", remark="FT_SECRET_KEY from environment; rotation procedure manual.")
ov("132", status="NOT STARTED", remark="No pre-commit hook or CI secret scan configured yet.")
# Category 12: cryptography
ov("139-140", app="Applicable", reason="MFA encryption key is derived from FT_SECRET_KEY.", status="IMPLEMENTED — NOT VERIFIED", remark="Key stored in environment, separate from database; rotation procedure manual.")
ov("141", app="Applicable", reason="Passwords are hashed; other data in SQLite is not encrypted.", status="NOT STARTED", remark="Database file encryption not implemented; local demo.")
ov("142", app="Applicable", reason="Production TLS not yet deployed.", status="NOT STARTED", remark="Local HTTP demo; production TLS pending.")
ov("143", status="VERIFIED PASS")
ov("144", app="Applicable", reason="TLS terminations must verify certificates in production.", status="NOT STARTED", remark="No outbound TLS client; TLS deployment pending.")
# Category 13: business logic
ov("147", app="Not Applicable", reason="No multi-stage approval workflow exists.", status="NOT APPLICABLE")
ov("149-150", status="VERIFIED PASS", remark="Replay prevention and duplicate handling tested.")
ov("151-154", status="VERIFIED PASS")
ov("155", app="Not Applicable", reason="No prices or client-supplied permissions/quantities; backend is source of truth.", status="NOT APPLICABLE")
# Category 15: supply chain
ov("170", status="VERIFIED PASS", remark="Full pip-audit resolved 38 dependencies (direct and transitive), 0 vulnerabilities.")
ov("173", status="NOT STARTED", remark="Unused-dependency removal not yet audited.")
ov("174-179", status="IMPLEMENTED — NOT VERIFIED", remark="Pinned, minimal dependency list; provenance checked manually; no hash lockfile.")
ov("180", status="NOT STARTED", remark="No SBOM generated yet.")
# Category 16: GitHub/CI/CD
ov("185-186", app="Not Applicable", reason="No GitHub Actions workflows are present.", status="NOT APPLICABLE")
ov("181-184,187-192", status="NOT STARTED", remark="GitHub remote exists; branch protection and CI security gates must be configured in repository settings.")
# Category 19: cloud/production
ov("217", app="Applicable", reason="Production HTTPS must be enforced when deployed.", status="IMPLEMENTED — NOT VERIFIED", remark="HSTS enabled for HTTPS/production requests; no production deployment exists.")
ov("218-221", status="NOT STARTED", remark="Production TLS and DNS infrastructure not deployed.")
ov("222-224,226-227", app="Not Applicable", reason="No cloud infrastructure or public server deployment in local-first scope.", status="NOT APPLICABLE")
ov("225", status="VERIFIED PASS", remark="FastAPI debug is off; generic error handlers tested.")
ov("228", status="NOT STARTED", remark="No infrastructure/container/OS scan targets in repository.")
# Category 20: error handling
ov("239", status="IMPLEMENTED — NOT VERIFIED", remark="Diagnostics go to stderr with redaction; no central protected log store.")
# Category 21: audit/monitoring
ov("243", status="IMPLEMENTED — NOT VERIFIED", remark="Auth failures are audited; 403 denials are not separately audited.")
ov("246", status="IMPLEMENTED — NOT VERIFIED", remark="Audit table has no delete endpoint; database file protection is OS-level.")
ov("247-250,252", status="NOT STARTED", remark="No log retention, monitoring or alerting stack in local-first scope.")
ov("251", status="IMPLEMENTED — NOT VERIFIED", remark="Lockout and rate limiting detect abusive login/API use; no external alerting.")
# Category 22: privacy
ov("253", status="VERIFIED PASS", remark="Only username, email, full name and account state are stored.")
ov("254-255", status="IMPLEMENTED — NOT VERIFIED", remark="Data inventory and privacy design documented in 14_PRIVACY_AND_DATA_PROTECTION.md.")
ov("256-259,262-263", app="Not Applicable", reason="No public forms, cookies, marketing, tracking SDKs or minor accounts.", status="NOT APPLICABLE")
ov("260", status="NOT STARTED", remark="No self-service data access/correction/deletion endpoint; admin deactivation exists.")
ov("261", status="NOT STARTED", remark="Retention and disposal policy not implemented.")
ov("264", status="IMPLEMENTED — NOT VERIFIED", remark="Local demo privacy design only; formal legal review pending.")
# Category 23: backup/DR
ov("265-266,268-270,274-275", status="NOT STARTED", remark="Manual backup procedure only; automation, encryption, retention and RPO/RTO pending.")
ov("267", status="IMPLEMENTED — NOT VERIFIED", remark="backups/ is gitignored; file access is OS-level.")
ov("271-273", status="VERIFIED PASS", remark="Backup/restore test passes in an isolated temporary database.")
ov("276", status="IMPLEMENTED — NOT VERIFIED", remark="Backup/restore procedure documented and tested; periodic DR exercise pending.")
# Category 24: incident response
ov("277-281,287", status="IMPLEMENTED — NOT VERIFIED", remark="Plan templates exist; not yet exercised.")
ov("282", status="VERIFIED PASS", remark="Vulnerability register maintained with real scan and review evidence.")
ov("283-286,288", status="NOT STARTED", remark="Patch deadlines, periodic reviews, change detection and incident tests pending.")
# Category 25: testing
ov("289", status="IMPLEMENTED — NOT VERIFIED", remark="Threat model and security architecture exist; formal periodic review pending.")
ov("290", status="VERIFIED PASS", remark="Manual and independent AI-assisted code review completed for M01-M05.")
ov("291", status="VERIFIED PASS", remark="Bandit 1.9.4: 0 issues (10013 LOC).")
ov("292", status="NOT STARTED", remark="DAST/authorized dynamic testing not run.")
ov("293", status="VERIFIED PASS", remark="pip-audit 2.10.1: 38 dependencies, 0 vulnerabilities.")
ov("294", status="VERIFIED PASS", remark="Gitleaks worktree and history: 0 findings.")
ov("295-297", status="VERIFIED PASS", remark="Negative auth/authz/input/concurrency/performance tests pass.")
ov("298", status="VERIFIED PASS", remark="Independent verification review completed 2026-12-25; findings verified and fixed.")
ov("299", status="VERIFIED PASS", remark="Regression 148 passed; M05 environment security, replay and rate-limit tests added.")
ov("300", status="NOT STARTED", remark="No CI/deployment gate yet; production deployment not authorized.")


def parse_checklist() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    category = ""
    category_no = 0
    for line in CHECKLIST.read_text(encoding="utf-8").splitlines():
        heading = re.match(r"^## (\d+)\. (.+)$", line)
        if heading:
            # "1. Rules" is the document intro; categories are 2..26.
            category_no = int(heading.group(1)) - 1
            category = heading.group(2).strip()
            continue
        item = re.match(r"^\| (SEC-\d{3}) \| (.+) \|$", line)
        if item:
            rows.append({
                "id": item.group(1),
                "category_no": category_no,
                "category": category,
                "requirement": item.group(2).strip(),
            })
    return rows


def build_row(item: dict[str, str]) -> dict[str, str]:
    defaults = dict(CATS[item["category_no"]])
    fields = OVERRIDES.get(item["id"], {})
    merged = defaults | fields
    if merged.get("test") is None:
        merged["test"] = "—"
    row = {
        "Control_ID": item["id"],
        "Original_Category": item["category"],
        "Original_Requirement": item["requirement"],
        "FarmTwin_Applicability": merged["app"],
        "Applicability_Reason": merged["reason"],
        "Priority": merged["priority"],
        "Related_Module": merged["module"],
        "Implementation_Requirement": merged["impl"],
        "Source_File": merged["source"],
        "Test_ID": merged["test"],
        "Verification_Method": merged["method"],
        "Evidence_Reference": merged["evidence"],
        "Status": merged["status"],
        "Risk": merged["risk"],
        "Reviewer": "Developer (independent verification)",
        "Last_Verified_Date": DATE if merged["status"] in ("VERIFIED PASS", "FIXED AND RETESTED") else "",
        "Remarks": merged.get("remark", ""),
    }
    return row


def main() -> None:
    items = parse_checklist()
    if len(items) != 300 or items[0]["id"] != "SEC-001" or items[-1]["id"] != "SEC-300":
        raise SystemExit(f"Expected 300 controls, found {len(items)}")
    rows = [build_row(item) for item in items]
    with REGISTER.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["Status"]] = counts.get(row["Status"], 0) + 1
    print(f"Wrote {len(rows)} rows to {REGISTER}")
    for status, count in sorted(counts.items()):
        print(f"  {status}: {count}")


if __name__ == "__main__":
    main()
