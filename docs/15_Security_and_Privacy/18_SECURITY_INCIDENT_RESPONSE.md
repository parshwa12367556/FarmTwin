# FarmTwin – Security Incident Response Plan

| Field | Value |
|---|---|
| Document ID | SEC-IR |
| Title | Security Incident Response Plan |
| Version | 0.1.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial plan (security addendum) |

## 1. Purpose and status

This plan says what to do when a security event happens. **No incident has occurred. This is a plan only.** Incidents go into `17_VULNERABILITY_REGISTER.md` and the control register is updated.

## 2. Incident examples

| ID | Example | Typical severity |
|---|---|---|
| INC-A | Unauthorized login, stolen token, role escalation | High |
| INC-B | Unauthorized movement or pump command, or replay | Critical |
| INC-C | Rogue device or simulator publishes fake telemetry | High |
| INC-D | Leaked secret in repo, log, screenshot or frontend | High |
| INC-E | Suspicious upload, model tamper, bad AI data | Medium to High |
| INC-F | GPS track, farm location or crop image exposure | Medium |
| INC-G | Database or backup loss or corruption | High |
| INC-H | Physical safety event: E-stop failure, runaway motor or pump | Critical |

## 3. Response flow

```mermaid
flowchart TD
    S(["Event noticed"]) --> CON["Contain: stop actuators, power down or remove network if unsafe"]
    CON --> ISO["Isolate: disable device or user, revoke session, take system off the network"]
    ISO --> PRES["Preserve: copy logs, DB copy, scan reports, photos before changes"]
    PRES --> ASS["Assess: what was touched, how, who, which controls failed, severity"]
    ASS --> NOT["Inform project owner with facts only"]
    NOT --> FIX["Fix root cause and add or adjust a test"]
    FIX --> REC["Recover: restore from clean backup or patched build, verify with tests"]
    REC --> REG["Record: vulnerability register, control register, incident entry"]
    REG --> REV["Review: lessons learned, update threat model and plan"]
    REV --> E(["Close incident"])
```

Figure SEC-IR-1: Incident response flow. Source: `diagrams/SEC-IR_Fig-1.mmd`.

## 4. Stop and containment steps by situation

| Situation | Immediate action |
|---|---|
| Rover or pump acting unsafely | Press physical E-stop; use master disconnect if needed. Do not rely on the dashboard. |
| Unauthorized command suspected | Disable the device in dashboard or broker; stop the backend; preserve command and safety logs. |
| Stolen account or token | Disable the user, change `FT_SECRET_KEY` (all sessions end), preserve logs. |
| Leaked secret | Rotate that secret (SEC-SECRET §4), check broker, git history and logs. |
| Rogue device or simulator | Disable device, remove broker account, check ACL block. |
| Malicious upload or AI issue | Remove the file from service access, keep a copy for review, disable the route if needed, check the model version. |
| GPS or image exposure | Remove the access path or public link, check who accessed it if logs allow, inform owner. |
| Database or backup issue | Stop writes, keep broken copy for analysis, restore the last verified backup, run integrity check. |

## 5. Evidence to preserve

Copy before any fix: security and safety logs, backend log, broker log, database copy, relevant command and alert rows, uploaded file, AI result rows, scan reports, screenshots, git commit ID. Record UTC time, environment and build.

## 6. Roles

| Role | Who | Duty |
|---|---|---|
| Incident lead | Project Owner | Approves actions, decides on disclosure |
| Handler | Developer (one person) | Contain, preserve, fix, retest, write record |
| Reviewer | Project Owner or second person | Checks fix and evidence before closure |

One developer means the same person does several steps. The owner still approves closure and any risk acceptance.

## 7. Post-incident record template

| Field | Content |
|---|---|
| Incident ID | INC-nnn |
| Date and time (UTC) | — |
| Detected by | — |
| Type and severity | — |
| Affected assets and data | — |
| Root cause | — |
| Actions taken | — |
| Controls that failed or were missing | — |
| Fix and test added | — |
| Register entries updated | VUL-nnn, SEC-nnn |
| Closure approved by | — |

## 8. After deployment

Stage E checks include incident readiness review: contact list current, backup restore tested, logs available, secrets rotatable. All statuses `NOT STARTED`.

## 9. Incident log

| Incident ID | Date | Type | Severity | Status |
|---|---|---|---|---|
| — | — | No incidents reported | — | — |
