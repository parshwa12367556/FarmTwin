# Architecture Decision Records

| Field | Value |
|---|---|
| Document ID | PLAN-ARCH-05 |
| Title | Architecture Decision Records |
| Version | 0.3.0 |
| Status | Draft – for review |
| Date | 2026-12-22 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-PM-03, ADR-001 (DEC-014) |
| 0.3.0 | 2026-12-22 | Developer | Expanded to full Batch 3 decision analysis for DEC-008, DEC-012 and DEC-013; corrected stale DEC-014 state; added status rules and references |

## 1. Purpose

This document lists architecture decisions that are approved and decisions that are still open. For each requested open decision (DEC-008, DEC-012, DEC-013) it gives the question, options, advantages, disadvantages, security, performance, maintainability, resource needs, dependencies and a recommendation.

A decision stays `Pending decision` until the project owner approves one option in writing (FT-PM-03). This document does not mark any open decision as approved.

## 2. Scope

In scope: decisions that change the FarmTwin architecture, component responsibilities, interfaces, deployment or security controls. Full wording of the decision register is in FT-PM-03; this document mirrors it and adds analysis.

Out of scope: product scope changes, new modules, hardware selection (Batch 5) and AI model choice detail (Batch 6).

## 3. Design overview

### 3.1 Status rules

| Status | Meaning |
|---|---|
| Approved | The project owner approved the option in writing; it is the baseline |
| Pending decision | Open; needs owner approval; the recorded recommendation is a proposal only |
| Deferred | Moved to a later phase |
| Withdrawn | No longer needed |

Decision status in this document must match FT-PM-03. If they differ, FT-PM-03 is corrected first or the difference is raised, not silently changed.

### 3.2 Decisions in force (approved)

| ID | Title | Status | Summary |
|---|---|---|---|
| ADR-001 | Technology Stack | Approved (2026-12-21) | Final stack: Next.js, React.js, TypeScript, CSS; Python, FastAPI; SQLite only (`FarmTwin.db`); SQLAlchemy; MQTT + Mosquitto; Paho-MQTT; Three.js; Chart.js; Leaflet; ESP32 Arduino framework; Python + Google Colab. Closes DEC-004. Database rules DBR-01..DBR-10. Detail: `docs/03_System_Architecture/ADR-001-Technology-Stack.md`. |
| DEC-014 | Documentation structure | Approved (2026-12-21) | The numbered documentation tree (`00_Project_Management` .. `14_Final_Report_and_Delivery`) is the working structure for Batch 4 and later. FT-DOC / FT-PM documents stay as reference; no conflicting content in the two sets. |

### 3.3 Architecture decisions still open

| ID | Topic | Current proposal | Architecture impact | Status |
|---|---|---|---|---|
| DEC-001 | Batch placement of FT-DOC-13/14 | Batch 6 | Batch 3 references Digital Twin and AI architecture as Batch 6 | Pending decision |
| DEC-002 | Training framework | PyTorch | AI service model runtime; AI pipeline diagram | Pending decision |
| DEC-003 | Broker host | Local Mosquitto | Deployment and communication architecture (ENV-05 optional) | Pending decision |
| DEC-005 | Simulator approach | MQTT simulator, same schema | Data flow and test path | Pending decision |
| DEC-006 | WebSocket transport | FastAPI native WebSocket | `C-WS` and UI live-update design | Pending decision |
| DEC-007 | Roles and tokens | Multi-user with roles, access and refresh tokens | `C-AUTH`, UI permission-aware views, role checks | Pending decision |
| DEC-008 | Next.js serving architecture | Static export served by FastAPI (option b) | `C-WEB` serving, ports, deployment | Pending decision |
| DEC-009 | AI inference location | Local inference service | Deployment, AI availability behavior | Pending decision |
| DEC-010 | Hardware purchase trigger | After PH-09 | Hardware limits remain provisional | Pending decision |
| DEC-011 | Security folder link | `15_Security_and_Privacy/` is the working set | Security references in architecture docs | Pending decision |
| DEC-012 | Password hashing | Argon2id | `C-AUTH`, login flow, security design | Pending decision |
| DEC-013 | Development and testing tool selection | Gitleaks, Bandit, pip-audit, npm audit, OWASP ZAP baseline | Deployment/security evidence, phase gates | Pending decision |

## 4. Component responsibilities

| Decision | Components affected | Effect if approved as recommended |
|---|---|---|
| DEC-008 | `C-WEB`, `C-API`, `C-WS` | Static export served by FastAPI on port 8000: one HTTP port for pages, REST and WebSocket; no Node server at runtime |
| DEC-012 | `C-AUTH`, `C-API` | Argon2id password hashing with argon2-cffi; login test ST-AUTH-01 |
| DEC-013 | `C-OBS`, `C-DB`, repo tooling, deployment | Scan tools and timing per phase exit; evidence in security report templates 20 and 21 |
| DEC-001 | Documentation only | FT-DOC-13/14 stay Batch 6 references |
| DEC-006 | `C-WS`, `C-WEB` | Native FastAPI WebSocket `/ws` |
| DEC-007 | `C-AUTH`, `C-API`, `C-WEB` | Three roles (administrator, operator, viewer); token lifetimes |
| DEC-009 | `C-AIREST`, `C-AISERV` | Local AI service on localhost:8001 |
| DEC-003 | `C-BROKER` | Local Mosquitto on port 1883 |
| DEC-005 | `C-SIM` | Python simulator sharing the firmware schema |

## 5. Technical decisions

### 5.1 DEC-008 – Next.js serving architecture

**Question.** How does the FarmTwin Next.js frontend get served in development and in the demo?

**Context.** ADR-001 replaced the plain HTML/CSS/JS frontend with Next.js, React, TypeScript and CSS. The old DEC-008 options no longer apply and were revised in FT-PM-03. Development runs on one Windows laptop with 8 GB RAM. The backend is FastAPI on port 8000. The app uses REST and WebSocket `/ws`. The demo should work offline.

**Options.**

| Option | Description |
|---|---|
| (a) Next.js production build served by a local Next.js server | `next build` + `next start` on port 3000; browser calls FastAPI on port 8000 |
| (b) Next.js static export served by FastAPI | `next export` static files mounted or served by FastAPI on port 8000; same origin for pages, REST and WebSocket |

**Advantages and disadvantages.**

| Criterion | Option (a) Next.js server on 3000 | Option (b) Static export via FastAPI on 8000 |
|---|---|---|
| Advantages | Full Next.js runtime features; standard Next.js deployment; no FastAPI static-file handling | One backend process and one port for pages, REST and WebSocket; no Node process at runtime; less RAM than running Next.js server beside FastAPI; same-origin avoids CORS between UI and API |
| Disadvantages | A second runtime process on an 8 GB laptop; two ports and possible CORS setup; start order adds a step | Static export cannot use server-side rendering, server actions or dynamic server routes; Next.js server-only features are unavailable; FastAPI must serve static files and SPA fallback safely; build still uses Node |
| Performance | Extra Node server uses memory at runtime | Lower runtime memory; static files are cheap to serve |
| Maintainability | Two runtimes to start, stop and troubleshoot | One runtime at demo time; build step still needs Node |
| Resource need | Node + Next.js server + FastAPI + Mosquitto + AI service in 8 GB RAM | FastAPI + Mosquitto + AI service in 8 GB RAM; Node used only for build |

**Security assessment.** Option (a) needs CORS configuration for a second origin and exposes a second listening port; option (b) needs careful static path handling to avoid serving files outside the build output and needs an authenticated API for all data. In both options the frontend is presentation only; backend authorisation stays authoritative. No security choice depends on which option is approved.

**Dependencies.** DEC-007 (login flow and token storage in the browser), DEC-006 (WebSocket `/ws` path), ADR-001 (Next.js stack). Confirm in PH-02/PH-03 by measuring memory on the 8 GB laptop.

**Recommendation (proposed, not approved).** Option (b): Next.js static export served by FastAPI on port 8000. It keeps one runtime process and one port for the demo and avoids running a Node server beside FastAPI on 8 GB RAM. If the written docs need server-side rendering or server routes, option (a) becomes necessary.

**Approval status.** `Pending decision`. No owner approval is recorded.

### 5.2 DEC-012 – Password hashing using Argon2id

**Question.** Which password hash function does FarmTwin use for user accounts?

**Context.** M01 requires username and password login with only a salted hash stored (FR-M01-01, DBR-09). The backend is Python. SEC-301 requires Argon2id or a correctly configured bcrypt hash and names DEC-012 as the choice record.

**Options.**

| Option | Description |
|---|---|
| (a) Argon2id via `argon2-cffi` | Memory-hard key derivation; tuned parameters recorded in configuration |
| (b) bcrypt with an appropriate cost factor | Older but proven scheme; 72-byte input limit; work factor tuned to hardware |

**Advantages and disadvantages.**

| Criterion | Option (a) Argon2id | Option (b) bcrypt |
|---|---|---|
| Advantages | Current OWASP first choice; memory-hard; strong against GPU attacks; simple Python library; no truncation limit | Mature and widely deployed; simple library; well-understood cost factor |
| Disadvantages | Needs a parameter choice (memory, iterations, parallelism) and memory capacity on the laptop; adds one dependency | 72-byte password limit; no memory hardness; less preferred for new designs |
| Performance | Tuned cost; login is infrequent, so cost is acceptable; parameter values must be measured on the laptop | Fast enough with a tuned cost factor; also infrequent |
| Maintainability | One pinned dependency; parameters stored with the hash | One pinned dependency; parameters stored with the hash |
| Resource need | Small memory cost per login; fits 8 GB laptop | Smaller memory cost |
| Security | Memory-hard; recommended default | Acceptable if cost is set correctly; weaker than Argon2id against hardware attacks |

**Security assessment.** Both options meet DBR-09 (no plain-text passwords) and SEC-301. Option (a) gives a stronger default against offline cracking. In both cases: hashes are stored with salt and parameters, passwords are never logged, login failures are delayed or locked (SEC-306), and no default password ships (SEC-307).

**Dependencies.** M01 (PH-04), SEC-301, ST-AUTH-01, `requirements.txt` pinning (Batch 4+). Pick bcrypt (b) only if the Argon2id library cannot be pinned or installed on the target laptop.

**Recommendation (proposed, not approved).** Option (a): Argon2id via `argon2-cffi`, with parameters chosen and recorded during PH-04 on the target laptop.

**Approval status.** `Pending decision`. No owner approval is recorded.

### 5.3 DEC-013 – Development and testing tool selection

**Question.** Which security and testing tools does FarmTwin use, and when do they run?

**Context.** The stack is Python (FastAPI backend, AI service) and Next.js/TypeScript (frontend). There are no containers in scope. The development laptop has 8 GB RAM. Security-by-design requires scans with recorded evidence (`SEC-355..357`) and phase gates (SEC-ARCH, Section 5). No tool is installed at documentation stage.

**Options.**

| Option | Description |
|---|---|
| (a) Baseline set | Gitleaks (secret scan), Bandit (Python static analysis), pip-audit (Python dependencies), npm audit (Node dependencies), OWASP ZAP baseline scan on localhost at PH-06, PH-09 and PH-14 |
| (b) Extended set | Option (a) plus Semgrep, OSV-Scanner and container scanners now |

**Advantages and disadvantages.**

| Criterion | Option (a) Baseline set | Option (b) Extended set |
|---|---|---|
| Advantages | Covers secrets, Python static analysis, both dependency ecosystems and a basic dynamic web check; low install and RAM cost; matches the current stack and phase gates | More rules and coverage; broader scanner set |
| Disadvantages | Less rule breadth than Semgrep; no container scanning (no containers exist); manual code review and tests still required | Extra tools to learn, configure and run on 8 GB RAM with no containers in scope; overlaps Bandit and pip-audit; extra evidence work for one developer |
| Security | Meets SEC-355..357 with evidence in reports 20 and 21; automated results are evidence, not proof of absence | Potentially wider detection; higher chance of noise |
| Performance | Light scans per phase exit; ZAP baseline limited to localhost | Heavier scans; longer phase exits |
| Maintainability | Small tool set, documented commands and dates | More tools and configurations to maintain |
| Resource need | Fits 8 GB laptop | Extra memory and time; container scanners have no target in scope |
| Dependencies | Pinned Python/Node tools; DEC-008 serving choice (ZAP target URL); owner approval for ZAP runs | Same as (a) plus extra toolchains |

**Security assessment.** Option (a) aligns with the recorded tool selection in `docs/15_Security_and_Privacy/05_SECURITY_ARCHITECTURE.md`, Section 6. Automated scans do not replace the 63 security tests and manual review. ZAP runs only on localhost with owner approval.

**Dependencies.** `requirements.txt` and `package.json` pinning, DEC-008 (URL of the local app), PH-04 onward phase gates, security report templates 20 and 21.

**Recommendation (proposed, not approved).** Option (a): Gitleaks, Bandit, pip-audit and npm audit per phase exit, plus OWASP ZAP baseline on localhost at PH-06, PH-09 and PH-14. Add tools only when a stated need appears.

**Approval status.** `Pending decision`. No owner approval is recorded.

## 6. Dependencies

| Decision | Depends on | Required by |
|---|---|---|
| DEC-008 | DEC-006 (WebSocket path), DEC-007 (login UI), ADR-001 | PH-02, PH-03, deployment (ARCH-09), UI/UX serving notes |
| DEC-012 | SEC-301, M01 requirements, Python dependency pinning | PH-04, login sequence and security tests |
| DEC-013 | Security architecture Section 6, dependency pinning, DEC-008 URL for ZAP | PH-04 onward; PH-06, PH-09, PH-14 gates |
| DEC-007 | M01 requirements, UI permission design | Authorization architecture and UI documents |
| DEC-006 | M03/M11 live updates, DEC-008 origin/CORS | Communication architecture, UI live updates |
| DEC-003 | Mosquitto local or cloud | Deployment, communication, hardware tests |
| DEC-009 | AI model memory measurement on 8 GB laptop | Deployment, AI failure behavior |
| DEC-001 | Batch plan in FT-PM-01 | Cross-references to FT-DOC-13/14 |

## 7. Interfaces

| Decision | Interface effect |
|---|---|
| DEC-008 | Browser origin and port for REST (`/api/...`) and WebSocket (`/ws`); CORS policy; static file serving route |
| DEC-012 | Login endpoint password verification interface; hash parameter record; no plain password in logs |
| DEC-013 | Developer command-line commands and report files (20_DEPENDENCY_AUDIT_REPORT, 21_SECRETS_SCAN_REPORT); ZAP target URL |
| DEC-006 | WebSocket `/ws` endpoint and event format |
| DEC-007 | Token claims (user, role, expiry), login/logout endpoints, role guard interface |

## 8. Data flow

| Decision | Data flow effect |
|---|---|
| DEC-008 | Browser loads Next.js static assets from FastAPI on port 8000; REST and WebSocket calls use the same origin (option b) or port 8000 from origin 3000 (option a) |
| DEC-012 | Password → backend verification → hash comparison → token issue; hash never leaves the database |
| DEC-013 | Scan outputs → security reports and vulnerability register; findings → fix → retest evidence |
| DEC-007 | Credentials → token → role claim → route/WebSocket authorisation decision |

## 9. Security considerations

This document does not approve any open decision. Security notes:

1. DEC-008 does not change backend authorisation. In both options the browser is untrusted input and the backend checks role on every route (`SEC-303`).
2. DEC-012 must prevent plain-text storage (DBR-09) and weak hashing; password hashes, salts and parameters are never logged (`SEC-314`, `SEC-352`).
3. DEC-013 evidence is recorded with tool version, command and date; a scan pass is not proof that no vulnerability exists. Findings stay open until retest (`SEC-359`).
4. DEC-007 roles are enforced on the backend; menu visibility is not authorisation (`SEC-303`).
5. Baseline controls SEC-001..SEC-300 are not mapped yet (BLK-01). All security statuses remain `NOT STARTED`.

## 10. Error and failure handling

| Decision | Failure behaviour |
|---|---|
| DEC-008 | If the static frontend cannot be served, the API and rover safety still run; UI shows an error; no fallback to an untrusted origin |
| DEC-012 | If the hash library cannot be pinned, fall back only after owner approval to bcrypt; if verification fails, generic login error, event logged |
| DEC-013 | If a tool cannot run, the phase gate cannot close; record the blocker, do not silently skip the scan |
| DEC-007 | Invalid or expired token → 401; wrong role → 403; repeated login failures → delay or lock (SEC-306) |
| Any decision not approved | The text stays `Pending decision`; the recommended option is written as proposed only |

## 11. Limitations

1. The recommendations in this document are analyses, not approvals. No decision is marked approved without the owner's written choice.
2. Memory, performance and cost estimates are qualitative. They are not measurements.
3. DEC-008 option (b) limits Next.js server-side features. If a later requirement needs them, DEC-008 must be reopened.
4. DEC-012 parameters depend on the target laptop and must be measured in PH-04.
5. DEC-013 tool availability and false-positive rates are not tested.
6. Other open decisions (DEC-001..007, 009..011) are only summarized here; detailed analysis may be added when the related batch starts.

## 12. Design assumptions

| Assumption | Basis |
|---|---|
| The owner wants decisions recorded in FT-PM-03 with the exact chosen option | FT-PM-03, Section 1 |
| One developer runs all tools on one 8 GB laptop | ASM-001, ASM-002 |
| No containers are used in the approved architecture | ADR-001 excludes container infrastructure; no container requirement exists |
| The demo runs on localhost, so ZAP baseline scans localhost | DEC-013 recorded recommendation |
| Frontend has a Node toolchain for build only if DEC-008 option (b) is approved | ADR-001 consequence |

## 13. Acceptance criteria

| ID | Criterion | Verification |
|---|---|---|
| AC-ADR-01 | DEC-008, DEC-012 and DEC-013 each have question, options, advantages, disadvantages, security, performance, maintainability, resources, dependencies, recommendation and approval status | Document review |
| AC-ADR-02 | All three remain `Pending decision` until the owner approves | Comparison with FT-PM-03 |
| AC-ADR-03 | Approved decisions (ADR-001, DEC-014) are stated correctly | Review |
| AC-ADR-04 | No approval is invented; no stale DEC-014 open reference remains in Batch 3 docs | Consistency check |
| AC-ADR-05 | Open decisions match FT-PM-03 IDs and wording | Cross-check |

## 14. References

| Reference | Path |
|---|---|
| Decision register | `docs/00_Project_Management/FT-PM-03_Decision_Register.md` |
| Technology stack decision | `docs/03_System_Architecture/ADR-001-Technology-Stack.md` |
| Technology stack (Batch 3) | `02_System_Architecture/04_Technology_Stack.md` |
| System architecture overview | `02_System_Architecture/01_System_Architecture_Overview.md` |
| Deployment architecture | `02_System_Architecture/09_Deployment_Architecture.md` |
| Security architecture | `docs/15_Security_and_Privacy/05_SECURITY_ARCHITECTURE.md` |
| Authentication and authorization | `docs/15_Security_and_Privacy/06_AUTHENTICATION_AND_AUTHORIZATION.md` |
| Secrets and dependency management | `docs/15_Security_and_Privacy/10_SECRETS_AND_DEPENDENCY_MANAGEMENT.md` |
| Batch 3 review report | `docs/00_Project_Management/12_Batch_3_Review_Report.md` |

## 15. Status

`Draft – for review`. DEC-008, DEC-012 and DEC-013 are `Pending decision`. Nothing is `Implemented` or `Tested`.
