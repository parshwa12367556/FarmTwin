# Project Final Report

| Field | Value |
|---|---|
| Document ID | PLAN-FIN-01 |
| Title | Project Final Report |
| Version | 1.1.0 |
| Status | Consolidated delivery status with verified evidence |
| Date | 2026-12-31 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover (PostgreSQL backend + Next.js frontend, FM01–FM22) |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created from the `14_Final_Report_and_Delivery` structure request |
| 1.0.0 | 2026-12-30 | Developer | Consolidated Section 16 delivery status, PostgreSQL verification, frontend redesign, browser E2E evidence and open limitations |
| 1.1.0 | 2026-12-31 | Developer | Added full responsive UI/UX implementation and browser-emulation viewport matrix (13 cases × 23 views), mobile drawer/bottom navigation/safe areas/touch targets and five responsive screenshots |

## 1. Purpose and scope

FarmTwin is an authenticated Smart Agriculture platform integrating 22 functional modules (FM01–FM22) through a FastAPI/SQLAlchemy backend and a Next.js App Router frontend. This report states what is implemented and verified, what is implemented but needs further verification, what is partially completed, and what remains blocked by external dependencies. No synthetic telemetry, fabricated GPS positions, seeded demo farms or invented AI predictions are created by the application.

## 2. Section 16 — 12 deliverable items and status

Status vocabulary: `COMPLETED — VERIFIED | IMPLEMENTED — NEEDS VERIFICATION | PARTIALLY COMPLETED | BLOCKED`.

| # | Deliverable | Status | Evidence / qualification |
|---:|---|---|---|
| 1 | Requirements and scope coverage across FM01–FM22 | **COMPLETED — VERIFIED** | `frontend/src/App.tsx` maps all 22 modules plus `SETUP` into exactly 12 sidebar groups; browser sweep rendered all 23 views with 0 error banners and 0 console errors. |
| 2 | System architecture and same-origin frontend/backend integration | **COMPLETED — VERIFIED** | Next.js rewrite `/api/:path*` → `http://127.0.0.1:8000` (`FT_API_TARGET` override) shares origin for REST and SSE; `sessionStorage` bearer tokens + refresh; device secrets only in `sessionStorage` (`ft_device_secrets`); `npm run typecheck` and `npm run build` pass on Next.js 16.5.3. |
| 3 | PostgreSQL database, migrations and lossless SQLite cutover | **COMPLETED — VERIFIED** | PostgreSQL 19 active target (`ADR-002`), revision `a8b4c2d9e1f3`, separate `farmtwin` / `farmtwin_test` / `farmtwin_dev` databases, credentials only in gitignored `backend/.env`. Cutover preserved 75/75 source rows verbatim plus 3 additive seed rows; 102 FKs, 58 unique checks, sequences aligned; backup in `backend/backups/sqlite_pre_migration/20261230T015844Z/`. `farmtwin_test` `downgrade base` → `upgrade head` verified 57 tables, `citext`, 4 partial indexes, 2 append-only triggers and 0 metadata diffs. |
| 4 | Backend API and business logic (FM01–FM22) | **PARTIALLY COMPLETED** | 288 backend tests pass on both SQLite and PostgreSQL. Documented gaps remain: stubbed M03 irrigation/water/power/alerts overviews, M08/M15/M16/M19–M22 CRUD/metadata stubs, M13 automatic alert rules never fire, M14 analytics/retention stubs, SQLite-only `backup_service`, M07 admin boundary verification 404 and operator `verify=False` overwriting verified sensor positions, and extended-router null-target cross-user IDOR (`extended/router.py:319-324`) plus unchecked `/ai/advisories` `farm_zone_id`. |
| 5 | Authentication, authorization and security controls | **PARTIALLY COMPLETED** | RBAC, permissions, audit logging, password history, session handling, MFA scaffolding, `bandit -r app -x tests -f txt -q` = 0 issues, `gitleaks dir . --no-banner` = 0 leaks. Unresolved: MQTT lacks per-device auth/HMAC and startup race leaves `NotIntegratedTransport` (`main.py:266-275`); SSE authorization frozen at connect; refresh/forgot/reset/MFA routes lack rate limits; `expose_reset_token` lacks production guard; MFA enroll lacks password reauth/TOTP replay protection; sliding refresh lifetime unbounded. `pip-audit` and CodeQL CLI were unavailable in this environment and were not re-run. |
| 6 | Frontend visual redesign and reusable design system | **COMPLETED — VERIFIED** | `frontend/src/styles.css` implements the exact palette (`--ft-bg:#F8F6F0`, `--ft-surface:#FEFCF6`, `--ft-green-soft:#BAEFCC`, `--ft-sage:#9ED2B1`, `--ft-primary:#176B45`, `--ft-forest:#123B2A`, `--ft-aqua:#B7ECEF`, `--ft-text:#1B1C18`, `--ft-text-secondary:#474743`, `--ft-border:#DCDAD3`), radii 8/12/16/20px and `--ft-shadow-soft`. Shared Card/Button/Form/Table/Badge/State primitives in `ui.tsx`; AA contrast ratios 5.06:1–16.70:1; `:focus-visible` and reduced motion. Forest-green sidebar with exactly 12 groups in the required order; header search, breadcrumbs, farm selector, notifications, account menu and logout. See `docs/03_UI_UX_Design/02_Design_System.md` and `04_Navigation_Structure.md`. |
| 7 | Add Farm GPS boundary registration and Digital Twin parity | **COMPLETED — VERIFIED** | `BoundaryMapPicker.tsx` (Esri satellite / OSM tiles, draw/add/remove/undo/clear, GPS, jump-to-coordinates, live area, keyboard/touch) and `SetupView.tsx` with exact label **"Farm Utara Number (7/12 or Land Record Number)"** immediately after Farm name and no other Utara/land-record fields. Browser E2E drew 4 vertices, reviewed, saved `E2E North Field` (farm_id 6, `7/12`, 7.21 acres) into `farmtwin_test`; `/api/v1/digital-twin/farms/6/state` and FM11 rendered the identical authoritative M07 coordinates. |
| 8 | Digital Twin real-time state (REST + SSE) and 3D/2D views | **COMPLETED — VERIFIED** | Read-only FM11 renders real backend state with 3D scene / split / 2D GIS modes, layer toggles, selection and activity; PG snapshot revision race fixed via `SELECT … FOR UPDATE` + `revision = max(twin_state.revision, max_snapshot_revision) + 1`. Qualification: `TwinScene3D.tsx` is a 2D canvas isometric projection, not WebGL/three.js; no physical robot telemetry is connected yet. |
| 9 | AI and Advisory interfaces (contracts, real persistence) | **COMPLETED — VERIFIED** | FM19–FM22 share `AiModuleView.tsx`, display an explicit backend-integration scope notice and record models, inferences and advisories through real endpoints; empty states show only stored data. No classification results or fertilizer recommendations are synthesized. |
| 10 | Responsive layouts, accessibility and UI evidence | **IMPLEMENTED — NEEDS VERIFICATION** | Full responsive implementation: device-category breakpoints (320–374, 375–479, 480–767, 768–1023, 1024–1279, 1280–1535, ≥1536), mobile bottom navigation and permission-gated drawer with search and active-farm selector, safe-area insets, ≥44×44px touch targets, adaptive grids/forms/tables/charts/dialogs/map/Digital Twin. Browser-emulation matrix (same-origin sized iframes on Chromium): 13 viewport cases (320×568, 375×667, 390×844, 430×932, 667×375, 768×1024, 820×1180, 1024×768, 1180×820, 1280×800, 1366×768, 1440×900, 1920×1080) × 23 views = 0 horizontal overflow, 0 error banners, 0 clipped controls, 0 undersized touch targets; interactive drawer/bottom-nav/popover/map/twin checks at 375×667; 0 console errors; AA contrast ratios 5.06:1–16.70:1; nine screenshots in `docs/14_Final_Report_and_Delivery/screenshots/`. Qualification: **browser emulation only** — no real Android/iPhone/iPad hardware testing and no automated axe/Lighthouse audit, so physical-device and automated accessibility verification remain open. |
| 11 | Automated testing and verification evidence | **COMPLETED — VERIFIED** | Full backend regression: 288 passed / 0 failed on SQLite and 288 passed / 0 failed on PostgreSQL with isolated per-test schemas; targeted M01 user/role + security tests passed after the role-less-user listing fix (`user_repo.list_users` filters to users with role links; `user_service.get_user` returns 404 for incomplete users). `npm run typecheck` and `npm run build` pass; Bandit and Gitleaks clean. |
| 12 | MQTT/ESP32 hardware connectivity and AI model training/inference execution | **BLOCKED** | Deferred by specification: no MQTT broker, ESP32 device, certificates or wiring; `NotIntegratedTransport` remains active until broker settings are supplied. No dataset training or YOLO/TabPFN/LSTM inference runtime is deployed; only documented API/UI contracts exist. |

## 3. Key verification runs

| Check | Command / environment | Result |
|---|---|---|
| SQLite regression | `python -m pytest -q --durations=10` | 288 passed, 0 failed |
| PostgreSQL regression | `FT_TEST_DATABASE_URL` → `farmtwin_test`, temporary per-test schemas | 288 passed, 0 failed |
| Targeted M01 tests | `python -m pytest -q tests/api/test_users_roles_api.py tests/security/test_security.py` | 19 passed, 0 failed |
| Frontend typecheck | `npm run typecheck` | pass |
| Frontend production build | `npm run build` | pass (Next.js 16.5.3 Turbopack) |
| Static security analysis | `python -m bandit -r app -x tests -f txt -q` | 0 issues |
| Secret scanning | `gitleaks dir . --no-banner` | 0 leaks |
| Browser E2E | `http://localhost:5173` against port 8001 / `farmtwin_test` | 23 views, exact 12 groups, exact palette, 0 horizontal overflow, 0 console errors, boundary save + twin parity verified |
| Responsive viewport matrix | Same-origin iframe emulation in Chromium, 13 viewport sizes × 23 views | 0 horizontal overflow, 0 error banners, 0 clipped controls, 0 mobile touch targets <44px; interactive drawer/bottom-nav/popover/map/twin checks passed at 375×667 |
| Frontend final checks | `npm run typecheck`, `npm run build` | pass (Next.js 16.5.3 Turbopack, no warnings) |

## 4. Screenshots and evidence files

- `docs/14_Final_Report_and_Delivery/screenshots/01-overview-desktop.png` — FM03 Main Dashboard, light shell and forest-green sidebar.
- `docs/14_Final_Report_and_Delivery/screenshots/02-farm-gps-boundary-satellite-map.png` — Add Farm GPS Boundary satellite map and exact Utara field.
- `docs/14_Final_Report_and_Delivery/screenshots/03-digital-twin-3d.png` — FM11 3D Digital Twin viewport with real backend state.
- `docs/14_Final_Report_and_Delivery/screenshots/04-digital-twin-narrow.png` — Narrow viewport capture for responsive inspection.
- `docs/14_Final_Report_and_Delivery/screenshots/05-responsive-phone-375x667-overview.png` — 375×667 phone Overview with bottom navigation and compact header.
- `docs/14_Final_Report_and_Delivery/screenshots/06-responsive-phone-375x667-boundary-map.png` — 375×667 phone satellite boundary map with sticky review bar above bottom navigation.
- `docs/14_Final_Report_and_Delivery/screenshots/07-responsive-phone-375x667-digital-twin.png` — 375×667 phone Digital Twin with full-width mode switch and collapsible details.
- `docs/14_Final_Report_and_Delivery/screenshots/08-responsive-tablet-768x720-drawer.png` — 768px tablet slide-in forest-green navigation drawer with search and active-farm selector.
- `docs/14_Final_Report_and_Delivery/screenshots/09-responsive-small-desktop-1024x768.png` — 1024×768 small desktop persistent sidebar and single-column content grids.

## 5. Known limitations and unresolved findings

1. **Hardware/IoT:** MQTT per-device authentication/HMAC and startup race (`main.py:266-275`); no live ESP32 connectivity.
2. **Security hardening:** extended-router null-target IDOR, unchecked `/ai/advisories` `farm_zone_id`, SSE auth frozen at connect, missing rate limits on token/MFA/recovery routes, `expose_reset_token` production guard, MFA enroll password reauth and TOTP replay protection, unbounded sliding refresh lifetime.
3. **Partial backend contracts:** M03 non-soil overviews, M08/M15/M16/M19–M22 CRUD/metadata stubs, M13 automatic alerts, M14 analytics/retention, SQLite-only backup service, M07 boundary verification gaps.
4. **Digital Twin rendering:** 3D mode is a 2D canvas isometric projection (no WebGL/three.js dependency); no live hardware stream.
5. **Verification gaps:** responsive layout was verified by Chromium browser emulation only (13 viewport sizes × 23 views); automated axe/Lighthouse accessibility audit, physical Android/iPhone/iPad device matrix, pip-audit and CodeQL CLI were not run in this environment; external satellite/OSM tiles require outbound internet with an explicit fallback notice when blocked.

## 6. Conclusion

The platform's backend, PostgreSQL migration, authentication, 22-module navigation and full frontend visual redesign are implemented and verified against real backend data. Delivery items blocked on external hardware or model-training infrastructure and the documented security/contract gaps are explicitly recorded rather than represented as complete. All changes remain uncommitted; no commit or push has been made without explicit permission.
