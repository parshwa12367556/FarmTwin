# NextJS Architecture

| Field | Value |
|---|---|
| Document ID | PLAN-FE-01 |
| Title | NextJS Architecture |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from ADR-001, FT-DOC-11 (DEC-014) |

## Frontend stack and architecture

- Stack: Next.js, React.js, TypeScript, CSS. Chart.js for charts, Three.js for the Twin, Leaflet for maps (ADR-001).
- The app is a single responsive dashboard covering all module views, role-aware menu and login state.
- Live state comes from the REST API and the WebSocket `/ws`; the browser never calls MQTT or the AI service directly.
- Serving method is pending (DEC-008): local Next.js server on port 3000 or static export served by FastAPI.
- Offline demo: no CDN, no external font or tracker; all packages bundled locally.

## Client parts

| Part | Responsibility |
|---|---|
| Shell | Routing, role-based menu, login state |
| API client | Typed REST calls, token attach, error display |
| WebSocket client | Connect, subscribe to device, reconnect with backoff, update store |
| Client store | Latest snapshot per device, alert list, command state |
| Views | Panels bound to the store; show source and stale labels |
| Twin, map, charts | Three.js, Leaflet, Chart.js components |

Source: FT-DOC-11 Section 8. Security rules: API and WS security design (SEC-API).

## Sources and status

- Source: ADR-001, FT-DOC-11. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
