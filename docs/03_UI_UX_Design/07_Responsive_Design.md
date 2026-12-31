# Responsive Design

| Field | Value |
|---|---|
| Document ID | PLAN-UX-07 |
| Title | Responsive Design |
| Version | 1.0.0 |
| Status | Implemented — browser-emulation verified |
| Date | 2026-12-31 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agriculture Platform (frontend) |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-07 (DEC-014) |
| 1.0.0 | 2026-12-31 | Developer | Implemented device-category responsive system, touch targets, bottom navigation, safe areas and full viewport-matrix verification |

## Device categories and content-driven breakpoints

Implementation lives in `frontend/src/styles.css`, `frontend/src/App.tsx`, `frontend/src/components/SetupView.tsx`, `frontend/src/components/TwinView.tsx` and `frontend/app/layout.tsx`. CSS Grid, Flexbox, `min()`, `max()` and `clamp()` are used; no responsive UI library was added.

| Range (px) | Category | Layout behaviour |
|---|---|---|
| 320–374 | Small phone | Compact header (menu, brand, bell, account), bottom navigation, single-column stacked cards, 2-column stat/reading grids, full-width forms, 44×44px touch targets |
| 375–479 | Standard phone | Same navigation; compact farm selector moved into drawer; `44px` inputs, selects and buttons; sticky boundary-review bar above bottom navigation |
| 480–767 | Large phone / small tablet portrait | Bottom navigation + drawer, responsive map height `min(62dvh, 440px)`, `4:3` twin viewports, full-width toolbar controls |
| 768–1023 | Android tablet / iPad portrait/landscape | Forest-green slide-in drawer with its own module search and active-farm selector, no bottom navigation, single-column content grids, `4:3` satellite map |
| 1024–1279 | Small desktop / tablet landscape | Persistent 236px forest sidebar, `viewport-grid.mode-split` collapses to one column, single-column detail grids |
| 1280–1535 | Standard desktop | Persistent 256px sidebar, two-column dashboard/operations/setup/twin detail grids, split 2D + 3D twin view where selected |
| ≥1536 | Large desktop | Same shell with centered `max-width: 1680px` content column |

## Responsive patterns

- **Header and navigation:** `viewport` export sets `width=device-width`, `initialScale=1`, `viewportFit=cover`. Safe-area insets (`env(safe-area-inset-*)`) are applied to the app shell, drawer, popovers, bottom navigation and login view. ≤1023px shows a 44×44px menu toggle and a drawer with module search, 12 permission-gated groups and active-farm selector; Escape or backdrop/close button dismisses it. ≤767px adds a fixed 5-item bottom navigation (Overview, Farm Map, Twin, Alerts, More) sized ≥44px per item with `aria-current` and active indication.
- **Forms and controls:** All inputs, selects, textareas and action buttons meet a 44×44px minimum at ≤767px or on coarse pointers (final CSS block overrides earlier component heights). No hover-only functionality; `:active` states and keyboard focus rings are provided.
- **Tables, charts and dialogs:** `.table-wrap` provides contained horizontal scrolling with touch momentum; cells truncate safely. SVGs (`.chart-svg`, `.twin-svg`, `.scene3d-canvas`) scale with `width: 100%` and responsive `aspect-ratio`; notification and account popovers become fixed-width bottom sheets above the bottom navigation on mobile.
- **Farm GPS boundary map (`BoundaryMapPicker`):** Touch pan/draw/remove via Pointer Events with pointer capture, ± zoom controls ≥44px, full-width tool strip, live area, coordinate jump and GPS controls; exact WGS84 vertices are rendered in the Digital Twin on every device.
- **Digital Twin (`TwinView`):** Read-only 3D/2D/split modes with full-width segmented control and collapsible `details.mobile-panel` for Inspector/status/event logs on mobile; dark forest + aqua viewport inside the light palette shell.
- **Motion:** `@media (prefers-reduced-motion: reduce)` disables transitions/animations.

## Verification matrix (browser emulation only)

Checked via same-origin iframes sized to each viewport on `http://localhost:5173` (Chromium in the OpenCode desktop browser). Each case loaded all 23 views (FM01–FM22 + SETUP) as `e2e_admin` against `farmtwin_test` and measured `documentElement.scrollWidth - clientWidth`, element bounding rects, error banners and mobile touch-target sizes. **No physical Android/iPhone/iPad hardware was available; these results are browser-emulation measurements, not real-device testing.**

| Viewport (w×h) | Views | Horizontal overflow | Error banners | Clipped controls | Touch targets <44px | Navigation |
|---|---:|---:|---:|---:|---:|---|
| 320×568 | 23 | 0 | 0 | 0 | 0 | Bottom nav + drawer |
| 375×667 | 23 | 0 | 0 | 0 | 0 | Bottom nav + drawer |
| 390×844 | 23 | 0 | 0 | 0 | 0 | Bottom nav + drawer |
| 430×932 | 23 | 0 | 0 | 0 | 0 | Bottom nav + drawer |
| 667×375 (phone landscape) | 23 | 0 | 0 | 0 | 0 | Bottom nav + drawer |
| 768×1024 | 23 | 0 | 0 | 0 | 0 | Drawer |
| 820×1180 | 23 | 0 | 0 | 0 | 0 | Drawer |
| 1024×768 | 23 | 0 | 0 | 0 | 0 | Persistent sidebar |
| 1180×820 (tablet landscape) | 23 | 0 | 0 | 0 | 0 | Persistent sidebar |
| 1280×800 | 23 | 0 | 0 | 0 | 0 | Persistent sidebar |
| 1366×768 | 23 | 0 | 0 | 0 | 0 | Persistent sidebar |
| 1440×900 | 23 | 0 | 0 | 0 | 0 | Persistent sidebar |
| 1920×1080 | 23 | 0 | 0 | 0 | 0 | Persistent sidebar |

Interactive emulation checks at 375×667: menu toggle 44×44px opens a 300px drawer containing all 12 groups, drawer search narrows to `Operations` for `irrigation`, drawer close/Escape/backdrop dismiss it, bottom navigation items are 71×61px, notification bell 44×44px opens a bottom popover with 8px side margins, boundary review bar sticks directly above the bottom navigation (bottom 605px vs nav top 605px), satellite map and Digital Twin canvases fit the content width, and the exact label **"Farm Utara Number (7/12 or Land Record Number)"** appears immediately after Farm name. Console errors: 0. Typecheck and production build pass.

Screenshots: `docs/14_Final_Report_and_Delivery/screenshots/05-responsive-phone-375x667-overview.png`, `06-responsive-phone-375x667-boundary-map.png`, `07-responsive-phone-375x667-digital-twin.png`, `08-responsive-tablet-768x720-drawer.png`, `09-responsive-small-desktop-1024x768.png`.

## Remaining limitations

- No physical device testing, no automated axe/Lighthouse audit, and no OS-level notch/safe-area hardware verification.
- Leaflet and Three.js from the original plan are intentionally not used: the implemented boundary map is a custom Web Mercator satellite/OSM canvas picker and the 3D Digital Twin is a 2D canvas projection driven by real M11 state (see `02_Design_System.md` and the final report).
