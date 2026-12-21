# FarmTwin – Security Architecture Plan

| Field | Value |
|---|---|
| Document ID | SEC-ARCH |
| Title | Security Architecture Plan |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (security addendum, Batch 1 integration) |
| 0.2.0 | 2026-12-21 | Developer | Recorded ADR-001: npm audit selected for the Next.js frontend; SQLite controls SEC-361..363 added to C-DB |

## 1. Purpose and status

This is the security architecture **plan**. It shows where each security control sits in the FarmTwin architecture, which threats it addresses, which phase builds it and how it will be verified. This is a proposal. No control is implemented or verified yet. Component IDs (`C-*`) match FT-DOC-09.

## 2. Defence layers

```mermaid
flowchart TB
    subgraph L7["L7 Process and supply chain"]
        P1["SEC-355..360: secret scans, dependency audits, backups, regression, release gate"]
    end
    subgraph L6["L6 Presentation (C-WEB, C-DT, C-MAP)"]
        W1["No secrets; output escaping; no tracker; labels from server events"]
    end
    subgraph L5["L5 Application (C-API, C-AUTH, C-WS)"]
        A1["Authn + RBAC on backend; input validation; CORS, limits, WS auth"]
    end
    subgraph L4["L4 Services and data (C-CMD, C-SAFE, C-INGEST, C-ALERT, C-DB)"]
        S1["Interlocks; replay protection; dedupe; parameterized queries; constraints"]
    end
    subgraph L3["L3 AI (C-AIREST, C-AISERV, C-FERT, C-KB, C-MODELS)"]
        I1["Upload checks; model versioning; confidence + abstain; sourced advice only"]
    end
    subgraph L2["L2 Communication (C-BROKER, C-MQTT, C-FW network)"]
        M1["Per-device credentials; topic ACL; TLS where supported; schema validation"]
    end
    subgraph L1["L1 Firmware and physical (C-FW, hardware)"]
        F1["Command validation; safe limits; deadman timeout; no auto-resume; E-stop cuts power; fuses"]
    end
    L7 --> L6 --> L5 --> L4 --> L3 --> L2 --> L1
```

Figure SEC-ARCH-1: Security layers. Source: `diagrams/SEC-ARCH_Fig-1.mmd`. Lower layers do not depend on higher layers for safety.

## 3. Controls by component

| Component | Security controls | Design file (planned) |
|---|---|---|
| C-AUTH, C-API | SEC-301..307, SEC-326, SEC-327, SEC-331, SEC-332, SEC-334 | 06, 07 |
| C-WS | SEC-302, SEC-333 | 07 |
| C-MQTT, C-INGEST | SEC-308..316, SEC-329, SEC-351 | 08 |
| C-CMD, C-SAFE | SEC-312, SEC-315, SEC-345 | 08, 13 |
| C-IRR | SEC-315, pump and tank interlocks (M08, M09) | 13 |
| C-ALERT | SEC-351, SEC-353 | 08 |
| C-DB | SEC-325, SEC-328, SEC-330, SEC-354, SEC-361..363 (SQLite foreign keys, transactions, WAL, retention per ADR-001) | 09 |
| C-AIREST, C-AISERV, C-FERT, C-KB, C-MODELS | SEC-335..341 | 11 |
| C-WEB, C-DT, C-MAP | SEC-336, SEC-342..344, SEC-346..350 | 11, 12, 14 |
| C-FW | SEC-317..324 | 08, 13 |
| C-SIM | SEC-343, SEC-344 | 08 |
| C-BROKER | SEC-308, SEC-309, SEC-313 | 08 |
| Hardware | SEC-320, SEC-322, HR-01..HR-12 | 13 |
| Repo, tools | SEC-314, SEC-355..360 | 10 |

## 4. Threat coverage map

| Threat | Primary controls |
|---|---|
| THR-01, THR-02, THR-03 | SEC-301..307, SEC-352 |
| THR-04, THR-16, THR-17 | SEC-303, SEC-333, SEC-342..345 |
| THR-05 | SEC-312, SEC-329 |
| THR-06, THR-07, THR-08 | SEC-308, SEC-309, SEC-313, SEC-316, SEC-343, SEC-344 |
| THR-09, THR-24 | SEC-311, SEC-353, SEC-356, SEC-359 |
| THR-10 | SEC-311, SEC-328, FR-M05-04, FR-M10-05 |
| THR-11..THR-14 | SEC-335..339 |
| THR-15 | SEC-340 |
| THR-18 | SEC-325..328 |
| THR-19 | SEC-314, SEC-317, SEC-355 |
| THR-20, THR-21, THR-22 | SEC-315, SEC-318..322, HR-01..HR-12 |
| THR-23 | SEC-327, SEC-341, SEC-347, SEC-348 |
| THR-25, THR-26 | SEC-330, SEC-352, SEC-354, SEC-358 |

## 5. Security gates per phase

| Phase | Required security work before the phase can close | Gate |
|---|---|---|
| PH-01 | Baseline, threat model, architecture plan, test strategy, SEC-301..360 requirements | G-00 |
| PH-02 | Frontend shell: no secrets in JS, no CDN, output escaping rules; API design review | G-01 |
| PH-03 | Database schema with constraints; parameterized query rule; validation schemas; auth design | G-01 |
| PH-04 | M01 auth and M02 device management built with tests; gitleaks, Bandit, pip-audit run | G-02 |
| PH-05 | Ingest validation, ranges, size and rate limits with tests | G-03 |
| PH-06 | Command auth, replay and timeout tests; simulator-based safety tests | G-03 |
| PH-07 | Irrigation and power interlock tests (backend layer) | G-04 |
| PH-08 | Broker credentials and ACL tests; WebSocket auth test; malformed message tests | G-04 |
| PH-09 | Twin security: server-event state only, source labels, sim/physical separation | G-05 |
| PH-10 | Alert, history and export access checks; privacy checks | G-05 |
| PH-11 | Dataset provenance and licence records; split leakage check | G-06 |
| PH-12 | Colab secret check; model artifact checksum and version registry | G-06 |
| PH-13 | Firmware review; simulator and hardware E-stop and safety tests; secure boot assessment; AI upload and prediction tests | G-07 |
| PH-14 | Full Stage D audit, scans, restore test, regression, vulnerability fixes, acceptance report | G-08 |
| After PH-14 | Stage E maintenance checks | G-09 |

## 6. Tool selection

No tool is installed at documentation stage. Selection is a proposal (DEC-013). Only tools that meet a stated need are selected.

| Tool | Purpose | Why it is needed | When | Evidence it produces |
|---|---|---|---|---|
| Gitleaks | Scan git history and files for secrets | Catches leaked tokens, device secrets, passwords | Before each phase exit and before demo | Secret scan report (file 21) |
| Bandit | Python static analysis for common security issues | Backend and AI service are Python | PH-04 onward, each phase exit | Static analysis report |
| pip-audit | Check pinned Python packages against known vulnerabilities | Dependencies are pinned in `requirements.txt` | Each phase exit, before release | Dependency audit report (file 20) |
| npm audit | Check Node packages of the Next.js frontend against known vulnerabilities | ADR-001 adds Next.js, React and TypeScript; the frontend has a `package.json` and lockfile | PH-02 onward, each phase exit, before release | Frontend dependency audit report (file 20) |
| OWASP ZAP (baseline scan) | Authorized dynamic test of the local web app | Checks headers, auth redirects, common web issues against the running local app | PH-06, PH-09, PH-14; only on localhost with owner approval | DAST report |

Not selected, with reasons:

| Tool | Reason not selected now |
|---|---|
| Semgrep | Overlaps with Bandit for this Python-only backend; revisit if rules beyond Bandit are needed |
| OSV-Scanner | pip-audit already covers Python; no other dependency ecosystems in the approved stack |
| Trivy, Syft, Grype | No container images or artifact registries in scope; revisit when container or cloud deployment is added |
| Secrets in frontend scan | Covered by Gitleaks |

Rules: automated results are evidence, not proof that no vulnerability exists. Every scan report is dated and names the tool version and command. Manual code review and the test cases in `15_SECURITY_TEST_PLAN.md` remain required.

## 7. Security acceptance criteria

Stage A item 14. Before PH-14 release acceptance, all of these must hold with evidence:

| ID | Criterion | Verification |
|---|---|---|
| SAC-01 | Every `Must` control is `VERIFIED PASS`, `NOT APPLICABLE` (with reason and approval) or has a written approved risk acceptance | Register review |
| SAC-02 | No open critical or high finding in the vulnerability register | Register review |
| SAC-03 | No secret in the repository or frontend files (scan report present) | Gitleaks report |
| SAC-04 | Auth, role and IDOR tests pass for every role | ST-AUTH, ST-API reports |
| SAC-05 | Replay and duplicate protection tests pass | ST-REPLAY reports |
| SAC-06 | MQTT credential, ACL and topic separation tests pass | ST-MQTT reports |
| SAC-07 | Firmware command validation and safety tests pass; E-stop test passed on real hardware | ST-FW, ST-ESTOP reports |
| SAC-08 | Upload and AI security tests pass; no AI path to actuators or chemical prescription | ST-UPLOAD, ST-AI reports |
| SAC-09 | Backup restore was tested and passed | ST-BACKUP report |
| SAC-10 | Regression suite passed after final fixes | ST-REG report |
| SAC-11 | Production security acceptance report signed by the owner | File 22 |
| SAC-12 | No production deployment without explicit owner authorization | Recorded approval |

Current status: all criteria `NOT STARTED`. No code exists yet.

## 8. Open items

| Ref | Item |
|---|---|
| BLK-01 | Baseline checklist text missing; applicability and CSV register pending |
| DEC-011 | Relation to `10_Security/` FT-DOC-44..48 |
| DEC-012 | Password hash choice |
| DEC-013 | Confirm tool selection and scan timing |
