# Navigation Structure

| Field | Value |
|---|---|
| Document ID | PLAN-UX-04 |
| Title | Navigation Structure |
| Version | 1.0.0 |
| Status | Implemented — verified in browser |
| Date | 2026-12-30 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin Next.js frontend (`frontend/src/App.tsx`) |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 1.0.0 | 2026-12-30 | Developer | Documented the implemented 12-group forest-green sidebar, permission gating and header search |

## 1. Exact 12 sidebar groups (in order)

| # | Group key | Label | Views | Required permission |
|---:|---|---|---|---|
| 1 | `overview` | Overview | FM03 Main Dashboard | `dashboard:view` |
| 2 | `farm-management` | Farm Management | SETUP Add Farm GPS Boundary, FM07 GPS & Mapping | `locations:manage`, `dashboard:view` |
| 3 | `robot-management` | Robot Management | FM02 Robots & Devices, FM12 IoT & Communication | `dashboard:view` |
| 4 | `monitoring` | Monitoring | FM04 Soil Monitoring, FM05 Environment | `dashboard:view` |
| 5 | `operations` | Operations | FM06 Movement & Control, FM08 Smart Irrigation, FM09 Water & Flow, FM10 Battery & Solar | `dashboard:view` |
| 6 | `digital-twin` | Digital Twin | FM11 3D Digital Twin | `dashboard:view` |
| 7 | `analytics` | Analytics | FM14 History & Analytics | `history:view` |
| 8 | `reports` | Reports | FM15 Reports & Export | `history:view` |
| 9 | `ai-advisory` | AI & Advisory | FM19 Crop & Disease AI, FM20 Pest & Risk AI, FM21 Nutrient & Fertilizer AI, FM22 Crop Protection Advisory | `advisory:view` |
| 10 | `notifications` | Notifications | FM13 Alerts & Notifications, FM17 Safety & Faults | `dashboard:view` |
| 11 | `settings` | Settings | FM16 Settings | `settings:manage` |
| 12 | `administration` | Administration | FM01 Auth & Users, FM18 Testing & Integration | `users:read`, `dashboard:view` |

`NAV_SECTIONS` in `App.tsx` is the single source of truth. `ALL_ITEMS`, `ITEM_BY_ID` and `SECTION_BY_ID` are derived from it. Administrators bypass explicit permission lists via `user.role === "administrator"`; every other role sees only items whose permission appears in `user.permissions`. Sections with zero accessible items are omitted.

## 2. Interaction behavior

- **Active indicator:** `.nav-section-btn.active` / `.nav-subitem.active` reflects the current `tab`; `.nav-section` carries `data-key` for deterministic verification.
- **Collapsible sections:** Multi-item sections toggle via button with `aria-expanded`; single-item sections render a module code badge instead of a chevron. Header search expands matching single-item sections so matching sub-items are reachable.
- **Header search:** `navQuery` filters `visibleSections` by group label, item label or module code; caption switches to `MATCHING MODULES`; Escape clears/closes menus.
- **Responsive:** <=1023px shows `.menu-toggle` and a 300px slide-in `.sidebar.open` with `.drawer-search`, `.mobile-farm-context`, `.sidebar-close` and `.sidebar-backdrop`; <=767px adds a fixed 5-item `.bottom-nav` (Overview, Farm Map, Twin, Alerts, More) above the safe-area inset; <=479px hides the compact header farm selector (available inside the drawer). See `07_Responsive_Design.md`.
- **Direct hash navigation:** `#FMxx` / `#SETUP` respects permissions; unauthorized hashes render `.permission-denied` with the missing permission and a route back to FM03.
- **Brand / home:** Clicking the FarmTwin logo navigates to FM03 (Main Dashboard).

## 3. Verified behavior

Browser E2E against the test backend confirmed:
- Administrator: exactly 12 groups in the specified order, sidebar `rgb(18, 59, 42)`.
- Search `irrigation` → `MATCHING MODULES`, group `Operations`, sub-item `🚿 Smart Irrigation FM08`.
- Viewer (`vieweruser`): 11 of 12 groups (Settings absent); direct `#FM16` → `🔒 Permission required … settings:manage … Go to Main Dashboard`.
- All 23 views (FM01–FM22 + SETUP) render with zero console errors and zero horizontal overflow at 798px width.
