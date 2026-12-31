# Design System

| Field | Value |
|---|---|
| Document ID | PLAN-UX-02 |
| Title | Design System |
| Version | 1.1.0 |
| Status | Implemented — verified in browser against the live test backend |
| Date | 2026-12-31 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover (Next.js App Router frontend) |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created from the `14_Final_Report_and_Delivery` structure request |
| 1.0.0 | 2026-12-30 | Developer | Replaced skeleton with the implemented Soft Minimal + Organic Modern + Premium SaaS design system, tokens, components, contrast verification and browser E2E evidence |
| 1.1.0 | 2026-12-31 | Developer | Added responsive layout/touch tokens, mobile bottom navigation and drawer, safe-area handling and browser-emulation viewport matrix evidence |

## 1. Purpose

Define the single visual and interaction language used by all FarmTwin frontend views (`FarmTwin/frontend/src/styles.css`, `src/App.tsx`, `src/components/*`, `src/modules/*`). The redesign keeps all existing REST/SSE integrations, authentication and permission checks unchanged; no mock telemetry, fake GPS positions or synthesized AI results are introduced.

## 2. Visual direction

- **Soft Minimal + Organic Modern + Premium SaaS.**
- Light neutral canvas (`--ft-bg`) with elevated near-white surfaces (`--ft-surface`), restrained botanical/sage/forest greens for identity and actions, aqua reserved primarily for Digital Twin elements, semantic status colors with AA-readable text pairings.
- Forest-green navigation shell, 8/12/16/20px radii, one soft shadow token, 160ms transitions, `prefers-reduced-motion` support, visible `:focus-visible` outlines.
- Restrained iconography (unicode glyphs with `aria-hidden="true"` on decorative icons), consistent typography scale (26/20/16/14px headings, 14px body, 12px labels/captions, 11px uppercase table headers and badges).

## 3. Exact palette tokens

Defined in `:root` of `FarmTwin/frontend/src/styles.css`:

| Token | Value | Use |
|---|---|---|
| `--ft-bg` | `#F8F6F0` | Page canvas |
| `--ft-surface` | `#FEFCF6` | Cards, topbar, inputs |
| `--ft-green-soft` | `#BAEFCC` | Active nav fill, subtle botanical accents |
| `--ft-sage` | `#9ED2B1` | Borders, soft statuses |
| `--ft-primary` | `#176B45` | Primary buttons, links, focus rings |
| `--ft-forest` | `#123B2A` | Sidebar background, strong headings |
| `--ft-aqua` | `#B7ECEF` | Digital Twin highlights |
| `--ft-text` | `#1B1C18` | Primary text |
| `--ft-text-secondary` | `#474743` | Secondary text, captions |
| `--ft-border` | `#DCDAD3` | Default borders |

Derived tokens: `--ft-surface-subtle: #F3F1E9`, `--ft-border-strong: #C8C6BC`, `--ft-primary-hover: #125737`, `--ft-primary-tint: #E7F6EC`, `--ft-aqua-tint: #E4F6F7`, `--ft-aqua-ink: #125864`, `--ft-success: #176B45`, `--ft-warning: #845500`, `--ft-critical: #A52C23`, `--ft-info: #185669`, `--ft-viewport-bg: #102D21`.

Radii: `--ft-radius-sm: 8px`, `--ft-radius-md: 12px`, `--ft-radius-lg: 16px`, `--ft-radius-xl: 20px`. Elevation: `--ft-shadow-soft: 0 2px 12px rgba(25, 45, 32, 0.045)`.

Responsive layout/touch tokens: `--ft-header-h: 64px`, `--ft-bottom-nav-h: 62px`, `--ft-sidebar-w: 256px`, `--ft-touch: 44px`. Fluid type uses `clamp()`, grids use `minmax(min(180px, 100%), 1fr)` and `min(300px, 86vw)` for the drawer, and spacing uses `clamp()` plus `env(safe-area-inset-*)` (see `07_Responsive_Design.md`).

### Contrast verification (WCAG 2.2 AA target)

Computed relative-luminance contrast ratios for the implemented pairings:

| Pairing | Ratio |
|---|---:|
| `--ft-text` on `--ft-bg` / `--ft-surface` | 15.85:1 / 16.70:1 |
| `--ft-text-secondary` on `--ft-bg` / `--ft-surface` | 8.64:1 / 9.10:1 |
| `#FFFFFF` on `--ft-forest` | 12.46:1 |
| `#FFFFFF` on `--ft-primary` | 6.51:1 |
| `--ft-forest` on `--ft-green-soft` | 9.68:1 |
| `--ft-primary` on `--ft-green-soft` | 5.06:1 |
| `--ft-success` on `--ft-success-bg` (`#E7F6EC`) | 5.83:1 |
| `--ft-warning` on `--ft-warning-bg` (`#FDF3DC`) | 5.80:1 |
| `--ft-critical` on `--ft-critical-bg` (`#FBEAE7`) | 6.04:1 |
| `--ft-info` on `--ft-info-bg` (`#E4F6F7`) | 7.31:1 |
| `--ft-aqua-ink` on `--ft-aqua-tint` | 7.22:1 |
| Input placeholder `#6D6D66` on `--ft-surface` | 5.08:1 |

All listed text pairings exceed 4.5:1. Automated axe/Lighthouse accessibility audit was not run in this environment; keyboard navigation, labels, focus states and reduced motion are implemented in code and manually checked in the browser.

## 4. Reusable component primitives (`src/components/ui.tsx`, `styles.css`)

- **Cards:** `.card`, `.card-head`, `.card-actions`; consistent 16px radius, 20px padding, soft shadow, `min-width: 0` to prevent overflow.
- **Buttons:** `.btn.primary`, `.btn.secondary`, `.btn.outline`, `.btn.danger`, `.btn.icon`, `.btn.ghost`, plus native `disabled` styling and `.spinner` for loading states.
- **Forms:** `.field`, `.form-stack`, `.form-row`, `.form-inline`, `.check-row`, `aria-invalid` critical border, `:focus` ring, `TextField`, `SelectField`, `NumberField` in `ui.tsx`.
- **Tables:** `.table-wrap` (horizontal scroll containment), `.data-table`, uppercase 11px headers, ellipsis overflow on long cells.
- **Status and states:** `.badge.tone-{ok,warn,bad,neutral}`, `.notice`, `.notice-success`, `.notice-info`, `.notice-error`, `.error-banner`, `.loading-row`, `.spinner`, `.empty-state`, `.permission-denied`.
- **Charts & visualization:** `Chart.tsx` (`LineChart`) uses palette tokens; `TwinMap2D.tsx` and `TwinScene3D.tsx` use a dark forest viewport (`#102D21`) with sage/aqua highlights inside the light shell. No legacy GitHub-dark literals remain in `src/`.

## 5. Navigation and header

`src/App.tsx` renders exactly 12 forest-green sidebar groups in this order: Overview, Farm Management, Robot Management, Monitoring, Operations, Digital Twin, Analytics, Reports, AI & Advisory, Notifications, Settings, Administration. Permission-gated visibility, active indicator, collapsible multi-item sections, `data-key` attributes, and header module search (`visibleSections`) are implemented; see `04_Navigation_Structure.md`.

The header contains the FarmTwin logo, breadcrumb/page title, active farm selector (fed by real `/api/v1/digital-twin/farms` data), module search, notifications popover, user account menu with logout. On screens <=900px the sidebar becomes an overlay drawer with backdrop; on <=620px the farm selector stays compact and visible.

## 6. Interactive farm GPS boundary registration

- `src/components/BoundaryMapPicker.tsx`: custom Web Mercator satellite viewport (Esri World Imagery, optional OSM streets) with no new npm dependencies; pan/zoom, draw/add/remove vertices, undo/clear, `navigator.geolocation` GPS centering/vertex add, jump-to-coordinates, live area calculation, keyboard pan/zoom/Enter/Backspace, graceful tile-error fallback, touch-usable pointer events.
- `src/components/SetupView.tsx`: exact field label **"Farm Utara Number (7/12 or Land Record Number)"** immediately after Farm name, with no duplicate Utara/land-record fields. Two-step draw → review & save flow validates vertices and calls `api.createBoundary`/`api.updateBoundary`; "View in Digital Twin →" navigates to FM11 with the same authoritative M07 coordinates.

## 7. Responsive and accessibility checks

Browser E2E (Chromium via in-app browser, `http://localhost:5173`, 798px viewport and 420px narrow capture) verified:

- `document.documentElement.scrollWidth === clientWidth` on all 23 views (FM01–FM22 + SETUP): no horizontal overflow.
- Exact computed tokens: `--ft-bg: #F8F6F0` (`rgb(248, 246, 240)`), sidebar `rgb(18, 59, 42)`.
- Header search filters groups and expands matching sub-items; Escape closes menus; role gating hides unauthorized groups and direct-hash navigation shows "Permission required".
- Boundary draw → review → save persisted real farm `E2E North Field` (farm_id 6, 7.21 acres, 4 vertices, Utara `7/12`) into `farmtwin_test`; FM11 rendered the identical stored boundary from `/api/v1/digital-twin/farms/6/state`.
- Loading, empty, error/success notices, validation and permission states render from real backend responses.

### Responsive verification (emulation)

All 23 views across 13 viewport cases (320×568, 375×667, 390×844, 430×932, 667×375, 768×1024, 820×1180, 1024×768, 1180×820, 1280×800, 1366×768, 1440×900, 1920×1080) recorded 0 horizontal overflow, 0 error banners, 0 clipped controls and 0 touch targets below 44×44px on phone/tablet sizes. Mobile drawer (12 permission-gated groups, module search, active-farm selector), 5-item bottom navigation, bottom-sheet popovers, sticky boundary review bar and collapsible Twin details were exercised interactively at 375×667. These are Chromium browser-emulation results only — no real device was tested.

Screenshots: `docs/14_Final_Report_and_Delivery/screenshots/` (`01-overview-desktop.png`, `02-farm-gps-boundary-satellite-map.png`, `03-digital-twin-3d.png`, `04-digital-twin-narrow.png`, `05-responsive-phone-375x667-overview.png`, `06-responsive-phone-375x667-boundary-map.png`, `07-responsive-phone-375x667-digital-twin.png`, `08-responsive-tablet-768x720-drawer.png`, `09-responsive-small-desktop-1024x768.png`).

## 8. Open verification items

- Automated accessibility audit (axe/Lighthouse) and physical device viewport matrix (real Android/iPhone/iPad hardware) not executed in this environment; responsive verification is browser-emulation only.
- Third-party satellite/OSM tiles require outbound internet; when blocked, the map shows an explicit tile-load notice while still allowing coordinate entry.
