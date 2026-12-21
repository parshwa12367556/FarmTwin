# FarmTwin – Security Framework Baseline

| Field | Value |
|---|---|
| Document ID | SEC-BASE |
| Title | Security Framework Baseline |
| Version | 0.4.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (security addendum, Batch 1 integration) |
| 0.2.0 | 2026-12-21 | Developer | Recorded ADR-001: SEC-361..363 and ST-DB-05..07; blocks updated |
| 0.3.0 | 2026-12-21 | Developer | Created design files 06–14 and plan/report templates 16–22 (21 of 23 files created; 01 and 03 blocked) |
| 0.4.0 | 2026-12-21 | Developer | Added placeholder 01 and header-only 03 CSV so all 23 paths exist; content still blocked by BLK-01 |

## 1. Purpose

This document sets security as a mandatory acceptance requirement for FarmTwin. It defines the baseline source, the rules for the security control register, the lifecycle stages, the document inventory and the verification schedule. Security work is done before, during and after each feature, not only before release.

## 2. Baseline source and status

| Item | Value |
|---|---|
| Baseline checklist | Universal Software Security Framework V1.0 – 300 Security Requirements Across 25 Categories |
| Control IDs | SEC-001 to SEC-300, kept exactly as given (checklist items 1–300) |
| Rule | Do not remove, renumber, rewrite or merge original controls |
| FarmTwin additions | SEC-301 to SEC-363 (Section 6 of this doc, detail in `02_FARMTWIN_SECURITY_REQUIREMENTS.md`) |
| Baseline text received | **No.** The 300-item checklist text is not in the project yet. Only the addendum rules arrived. |
| Where the original text goes | `01_UNIVERSAL_SECURITY_CHECKLIST.md` (verbatim copy) |
| Mapping result | `03_SECURITY_CONTROL_REGISTER.csv` (all 300 rows plus SEC-301..SEC-360) |

**Blocker:** the applicability mapping of SEC-001..SEC-300 and the CSV register cannot be made until the original checklist text is placed in the project. Do not fill row text from memory. The checklist must be the exact uploaded document.

## 3. Security document inventory

Folder: `docs/15_Security_and_Privacy/`.

| File | Content | State |
|---|---|---|
| `00_SECURITY_FRAMEWORK_BASELINE.md` | This document: rules, lifecycle, inventory, schedule | Created |
| `01_UNIVERSAL_SECURITY_CHECKLIST.md` | Exact copy of the 300-item checklist | Placeholder only – source text missing (BLK-01) |
| `02_FARMTWIN_SECURITY_REQUIREMENTS.md` | FarmTwin-specific controls SEC-301..SEC-363 | Created |
| `03_SECURITY_CONTROL_REGISTER.csv` | All 300 + 63 controls with the 17 required columns | Header row only, 0 data rows – needs SEC-001..SEC-300 text (BLK-01) |
| `04_THREAT_MODEL.md` | Assets, trust boundaries, attack surface, threats | Created (initial) |
| `05_SECURITY_ARCHITECTURE.md` | Security control layers, phase gates, tool plan | Created (plan) |
| `06_AUTHENTICATION_AND_AUTHORIZATION.md` | Login, hashing, tokens, roles, permission matrix | Created (design) |
| `07_API_AND_WEBSOCKET_SECURITY.md` | Input validation, limits, CORS, WS auth, error contract | Created (design) |
| `08_MQTT_AND_ESP32_SECURITY.md` | Broker config, ACL, command validation, limits, secure boot assessment | Created (design) |
| `09_DATABASE_AND_DATA_SECURITY.md` | ADR-001 rules to controls, SQLite pragmas, constraints, ownership, retention | Created (design) |
| `10_SECRETS_AND_DEPENDENCY_MANAGEMENT.md` | Secret inventory, rotation, pinning, audit tools | Created (plan) |
| `11_AI_AND_ML_SECURITY.md` | Upload pipeline, outputs as untrusted, dataset and model integrity | Created (design) |
| `12_DIGITAL_TWIN_SECURITY.md` | Server-state-only Twin, source labels, simul/physical separation | Created (design) |
| `13_HARDWARE_AND_PHYSICAL_SAFETY.md` | Hazards, defence layers, safety controls, safe test prerequisites | Created (analysis) |
| `14_PRIVACY_AND_DATA_PROTECTION.md` | Data inventory, privacy rules, access summary | Created (design) |
| `15_SECURITY_TEST_PLAN.md` | 63 security tests ST-... and evidence rules | Created (strategy) |
| `16_SECURITY_AUDIT_REPORT.md` | Audit results | Created (template – no audit run) |
| `17_VULNERABILITY_REGISTER.md` | Findings, fixes, retests | Created (open register – empty) |
| `18_SECURITY_INCIDENT_RESPONSE.md` | Incident steps, containment, post-incident record | Created (plan) |
| `19_BACKUP_AND_RECOVERY_SECURITY.md` | What to back up, rules, restore procedure, integrity checks | Created (plan) |
| `20_DEPENDENCY_AUDIT_REPORT.md` | Scan output (evidence only after a real run) | Created (template – no scan run) |
| `21_SECRETS_SCAN_REPORT.md` | Scan output (evidence only after a real run) | Created (template – no scan run) |
| `22_PRODUCTION_SECURITY_ACCEPTANCE.md` | Stage D checklist, acceptance criteria, sign-off | Created (template – not started) |

Note: files 16, 17, 20, 21 and 22 are empty report templates. They hold no results, no findings and no clean-scan claim. Fill them only from real tests, scans and audits. Files 01 and 03 exist only as placeholders (01 says it is not the checklist; 03 has the 17 column headers and 0 rows). Both stay blocked until the exact 300-item checklist text is placed in the project (BLK-01). Never fill them from memory.

Related planned documents in `10_Security/`: FT-DOC-44..48 (Batch 7). Their link to this set is DEC-011.

## 4. Control status values

The register uses only these values:

| Status | Rule |
|---|---|
| NOT STARTED | Default for every applicable control. |
| IN PROGRESS | Work has started. No result yet. |
| IMPLEMENTED — NOT VERIFIED | Code or configuration exists. No passing test yet. |
| VERIFIED PASS | A named test with a defined expected result passed, and evidence is recorded. |
| VERIFIED FAIL | A test failed. Stays visible until fixed and retested. |
| FIXED AND RETESTED | A failed control was fixed and a retest passed with evidence. |
| NOT APPLICABLE | Needs a written reason in `Remarks` and `Applicability_Reason`. |
| DEFERRED — RISK ACCEPTANCE REQUIRED | Needs written risk, owner and approval. |

Rules:

1. Documentation alone does not make a control implemented.
2. Implementation alone does not make a control verified.
3. A test needs a defined expected result.
4. A passing test needs recorded evidence: test ID, environment, date, result, report or source path.
5. A failed control stays visible until fixed and retested.
6. Never invent test evidence.
7. At documentation stage, every control is `NOT STARTED` or `NOT APPLICABLE`. None is `VERIFIED PASS`.

## 5. Security lifecycle

```mermaid
flowchart LR
    A["Stage A: Before development<br/>14 planning items + register"] --> B["Stage B: During development<br/>per module and feature"]
    B --> C["Stage C: After feature<br/>module verification + evidence"]
    C --> D["Stage D: Before final release<br/>full audit, scans, regression"]
    D --> E["Stage E: After deployment<br/>monitor, update, review"]
    C -->|failed control| B
    D -->|finding| B
```

Figure SEC-BASE-1: Security lifecycle. Source: `diagrams/SEC-BASE_Fig-1.mmd`.

| Stage | When | Key outputs | Gate to pass |
|---|---|---|---|
| A – Before development | Now, PH-01/PH-02 | Requirements, asset and data classification, trust boundaries, data flow, threat model, attack surface, auth/API/DB/MQTT/AI/hardware security designs, acceptance criteria, test plan, register | Register reviewed; Stage A evidence exists before the related feature starts |
| B – During development | Each phase and feature | Control check before coding, backend-enforced security, input validation, secret handling, security tests, code review, scans, evidence, fixes, register update | Applicable controls are implemented with tests before the module is marked done |
| C – After feature | End of each module | Auth boundary tests, bad input tests, log review, dependency and secret scan, error handling, regression, evidence, vulnerability register update | Module passes Stage C checks; register updated |
| D – Before final release | PH-14 | Full control review, app/API/DB/MQTT/device/firmware/AI/Twin/hardware security testing, dependency and secret scans, backup restore, final fixes, regression, independent review, acceptance report | No open critical finding; acceptance report approved |
| E – After deployment | After PH-14 | Monitoring, dependency updates, credential rotation, access review, vulnerability management, restore tests, incident readiness, regression, firmware maintenance, audits | Maintained as an ongoing checklist |

Stage A item list (must exist before the related feature starts): 1 requirements identification, 2 asset classification, 3 sensitive data classification, 4 trust boundaries, 5 data-flow analysis, 6 threat modelling, 7 attack-surface analysis, 8 auth/authz design, 9 API security design, 10 database security design, 11 MQTT/ESP32 security design, 12 AI security design, 13 hardware/physical safety analysis, 14 security acceptance criteria, 15 security test planning.

Current Stage A coverage: items 1, 3, 4, 5, 6, 7, 14, 15 started in this set. Items 2, 8–13 are planned in files 06–14 (see inventory). No feature may pass Stage A without its design file.

## 6. FarmTwin-specific additions

| Block | IDs | Area |
|---|---|---|
| 301–307 | 7 | Authentication, authorization, sessions |
| 308–316 | 9 | IoT and MQTT |
| 317–324 | 8 | ESP32 and hardware security |
| 325–334 | 10 | Database, API and WebSocket |
| 335–341 | 7 | AI and ML |
| 342–345 | 4 | Digital Twin |
| 346–350 | 5 | Privacy |
| 351–354 | 4 | Logging and monitoring |
| 355–360 | 6 | Process, tools, backups, release |
| 361–363 | 3 | SQLite integrity, concurrency and retention (ADR-001 database rules) |

The IDs follow SEC-300 without changing any original ID. Detail: `02_FARMTWIN_SECURITY_REQUIREMENTS.md`.

SQLite rules DBR-01..DBR-10 from ADR-001 map to SEC-328 (constraints), SEC-330 (file protection), SEC-358 (backup restore), SEC-361 (foreign keys, transactions), SEC-362 (WAL, busy timeout, concurrency) and SEC-363 (retention and archival).

## 7. Applicability method (for SEC-001..SEC-300)

When the checklist text arrives:

1. Copy the checklist verbatim into `01_UNIVERSAL_SECURITY_CHECKLIST.md`. Do not edit its wording.
2. For each item 1–300, create one CSV row with the exact ID, category and requirement text.
3. Set `FarmTwin_Applicability` to one of: `APPLICABLE`, `PARTIALLY APPLICABLE`, `NOT APPLICABLE` (initial release), `APPLICABLE WHEN CLOUD IS ADDED`.
4. Write a short `Applicability_Reason` for each row. Not-applicable rows need the reason and a reassessment trigger.
5. Set `Priority` (Must / Should / Could), `Related_Module` (M01..M22 or ALL), `Implementation_Requirement`, `Source_File`, `Test_ID` (from `15_SECURITY_TEST_PLAN.md`), `Verification_Method`.
6. Set `Status` to `NOT STARTED` or `NOT APPLICABLE`. Do not set `VERIFIED PASS` at documentation stage.
7. Fill `Evidence_Reference`, `Reviewer`, `Last_Verified_Date` only when real evidence exists.

Applicability rules already agreed:

| Topic | Applicability |
|---|---|
| Payment security | Not applicable (no payments in first release) |
| GraphQL security | Not applicable (REST only) |
| Native mobile app security | Not applicable (responsive web only) |
| File upload security | Applicable (crop images) |
| WebSocket security | Applicable |
| AI security | Applicable |
| Cloud security | Applicable only when cloud is added |
| Hardware and IoT security | Mandatory |

## 8. Register columns (fixed)

`Control_ID, Original_Category, Original_Requirement, FarmTwin_Applicability, Applicability_Reason, Priority, Related_Module, Implementation_Requirement, Source_File, Test_ID, Verification_Method, Evidence_Reference, Status, Risk, Reviewer, Last_Verified_Date, Remarks`

## 9. Verification schedule

| Gate | Phase / trigger | Security work | Evidence |
|---|---|---|---|
| G-00 | PH-01 (now) | Framework baseline, threat model, architecture plan, test strategy, specific controls; applicability of 300 controls after checklist arrives | This folder |
| G-01 | PH-02, PH-03 | Frontend shell, API and DB security design (auth, validation, constraints); register rows for M01–M03, M14–M16 set to IN PROGRESS | Files 06, 07, 09; design review |
| G-02 | PH-04 | M01 auth and M02 device management implemented and verified; secret handling; gitleaks and Bandit runs | ST-AUTH, ST-API, ST-SECRET, ST-SAST |
| G-03 | PH-05, PH-06 | MQTT ingest validation, limits, replay protection; M06/M07 command auth; simulator safety checks | ST-MQTT, ST-REPLAY, ST-RATE, ST-API |
| G-04 | PH-07, PH-08 | Irrigation and power interlocks (backend layer), MQTT ACL tests, WebSocket auth, broker hardening | ST-MQTT, ST-API, ST-FW (sim part) |
| G-05 | PH-09, PH-10 | Twin security and source labels; report and export access; privacy controls | ST-API, ST-DB, file 12, 14 |
| G-06 | PH-11, PH-12 | Dataset provenance, licence, train/test split, model artifact handling, Colab secret check | Files 11, 10; ST-AI |
| G-07 | PH-13 | Firmware review, ESP32 safety and E-stop tests, secure boot assessment, AI upload and prediction tests | ST-FW, ST-ESTOP, ST-AI, ST-UPLOAD |
| G-08 | PH-14 | Stage D full audit: DAST, dependency and secret scans, backup restore, regression, vulnerability fixes, acceptance report | Files 16, 17, 19, 20, 21, 22 |
| G-09 | After deployment | Stage E ongoing checks | Maintenance records |

No production deployment without explicit owner authorization.

## 10. Verification cycle per module

Before implementation: review applicable controls and threats. During implementation: add controls and security tests. After implementation: run tests and record evidence. Before integration: check cross-module permissions. Before release: full audit and fix of mandatory findings.

Example: M06 is not complete when forward, reverse and turn work. Its authorization, command validation, replay prevention, timeout, obstacle stop and E-stop behaviour must also be tested with evidence.

## 11. Standards and tools

References: OWASP ASVS, OWASP Top 10, OWASP API Security Top 10, OWASP WSTG, OWASP GenAI Security, NIST SSDF, CWE, CVSS. The selected tool list and reasons are in `05_SECURITY_ARCHITECTURE.md`, Section 6. No tool is installed at documentation stage.

## 12. Open items

| Ref | Item |
|---|---|
| BLK-01 | Original 300-item checklist text not received. Needed for file 01 and the CSV register. |
| DEC-011 | Link between `10_Security/` FT-DOC-44..48 and this folder |
| DEC-012 | Password hash choice: Argon2id or bcrypt |
| DEC-013 | Tool set and scan timing (proposal in 05_SECURITY_ARCHITECTURE.md) |
