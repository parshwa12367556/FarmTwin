# Security Policy

## Scope

FarmTwin is a local-first agricultural rover project (FastAPI backend, SQLite
database and planned ESP32/frontend modules). This policy covers the current
repository and the implemented backend modules M01-M04. It is not a
certification and does not cover production deployment, which is not
authorized.

## Supported Versions

Only the current `main` branch of this repository receives security fixes.
There are no released production versions yet.

| Version | Supported |
|---|---|
| main branch (development) | Yes |
| Any production deployment | Not yet authorized |

## Reporting a Vulnerability

Do not open a public issue for a security problem. Send a private report to
the project owner with:

- the affected file, endpoint or module;
- reproduction steps and expected impact;
- any proof-of-concept, with real secrets removed.

Do not include credentials, tokens, database contents or personal data in the
report. The owner will acknowledge the report, assess severity, record it in
`docs/15_Security_and_Privacy/17_VULNERABILITY_REGISTER.md` and coordinate a
fix and disclosure date. Critical and High findings block release until they
are fixed and retested.

## Security Baseline

- Universal checklist: `docs/15_Security_and_Privacy/01_UNIVERSAL_SECURITY_CHECKLIST.md`
- Control register: `docs/15_Security_and_Privacy/03_SECURITY_CONTROL_REGISTER.csv`
- Threat model: `docs/15_Security_and_Privacy/04_THREAT_MODEL.md`
- Incident response: `docs/15_Security_and_Privacy/18_SECURITY_INCIDENT_RESPONSE.md`
- Module security controls: `docs/backend/M01_Security_Controls.md` to
  `M04_Security_Controls.md`

## Secrets

Never commit real `.env` files, database files, device secrets or tokens.
`.env.example` holds placeholders only. If a secret is exposed, rotate it
first, then follow the incident-response procedure and record the event in
the vulnerability register.
