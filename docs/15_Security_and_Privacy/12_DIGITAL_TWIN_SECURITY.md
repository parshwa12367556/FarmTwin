# FarmTwin – Digital Twin Security Design

| Field | Value |
|---|---|
| Document ID | SEC-TWIN |
| Title | Digital Twin Security Design |
| Version | 0.1.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial design (security addendum) |

## 1. Purpose and status

This is the security design for the Three.js Digital Twin (M11, C-DT) and its state events. Architecture is in FT-DOC-13 (Batch 6). **Design only. No Twin code exists. No control is verified.**

## 2. Security rules

| ID | Rule | SEC |
|---|---|---|
| TW-01 | The Twin shows only server state from C-STATE over the authenticated WebSocket. It never reads MQTT, the AI service or the database directly. | 342 |
| TW-02 | No dashboard route, WebSocket message or form may set a sensor value, command state or device state. The Twin is read-only for state. | 342 |
| TW-03 | Movement and pump commands start from the normal control buttons and pass the same backend role check, interlock check and replay protection as any other command. | 345 |
| TW-04 | The measured or simulated label comes from the sender and is stored by the backend. The browser never sets it, and the simulator cannot send `measured`. | 343 |
| TW-05 | The simulator has its own device ID and broker credential. Broker ACLs stop it publishing to the rover topic. Backend commands go only to the selected device ID. | 344 |
| TW-06 | Every WebSocket subscribe checks the user's permission for that device before any state is sent. | 333 |
| TW-07 | WebSocket event data is validated against the event schema before display; unknown event types are ignored. | 342 |
| TW-08 | Text from devices or labels (fault codes, reasons) is displayed escaped. No HTML injection through state text. | 336 |
| TW-09 | The Twin labels its source: measured, simulated, command, ACK or GPS. It does not draw a position from a command or ACK. | 343 |
| TW-10 | No secret, token or internal credential is embedded in the Next.js frontend bundle. | 314 |
| TW-11 | Latest Twin snapshot state is stored in SQLite (`FarmTwin.db`) with the device record and restored on restart; it is a cache of reported state, not a new source of truth. | ADR-001 |

## 3. State sources shown by the Twin

| Display | Source | Label shown | SEC |
|---|---|---|---|
| Sensor values | Telemetry record from device | measured or simulated, plus timestamp | 343 |
| Movement state | Latest valid command state and ACK | command state: sent, acknowledged or stopped | 342 |
| Position | GPS report with accuracy | GPS measured; no position without a fix | FR-M07-05 |
| Pump state | Device report and command state | reported pump state and command state | 342 |
| Battery, solar | Telemetry | measured or simulated | 343 |
| Alerts, faults, E-stop | Alert and safety events | open, acknowledged, cleared | 342 |
| Offline device | Device status events | offline, last seen time; values marked stale | 342 |

A command marked `sent` is not shown as motion. Only an ACK or a reported state changes the movement display.

## 4. Simulated versus physical separation

| Control | Design for the prototype | SEC |
|---|---|---|
| Identity | Simulator device has `type = simulator`; rover has `type = rover`; each has its own broker account | 344 |
| Broker ACL | Each account can use only its own `farmtwin/v1/{device_id}/` subtree | 309, 344 |
| Command target | Backend publishes a command only to the selected device's `cmd` topic, never to all devices | 344 |
| Source label | Simulator code sends `source = simulated`; firmware sends `measured`; backend rejects or flags `measured` from a simulator identity | 343 |
| Mode switch | No UI control can move a rover into simulated mode or the reverse. Device type is set at registration by an administrator. | 344 |
| Local demo note | On the developer laptop the simulator and backend share the same machine. The separation above still applies through broker credentials and ACLs. | 344 |

## 5. Command path check (shared with M06 and M08)

1. User clicks a control in the dashboard or Twin panel.
2. Request goes to REST API with the user token.
3. Backend checks role (Operator or Administrator).
4. C-CMD checks one active movement command, E-stop state, device online state, battery, obstacle and mode.
5. C-CMD publishes to the target device topic only.
6. Device validates and sends ACK.
7. C-WS sends `command.update`; the Twin changes its movement state.

Any step failing leaves the Twin showing a refused or failed state with a reason. A button click alone never changes the display to moving or pumping.

## 6. Threat coverage

| Threat | Answer |
|---|---|
| THR-04 unauthorized command | TW-03, backend role and interlock checks |
| THR-06 fake `measured` data | TW-04, sender identity, SEC-343 |
| THR-16 client-side Twin manipulation | TW-01, TW-02, TW-06, TW-07 |
| THR-17 simulator driving rover | TW-05, SEC-344 |
| THR-12 script injection in labels | TW-08 |
| THR-19 secrets in frontend bundle | TW-10 |

## 7. Verification

Tests: ST-API-04, ST-API-06, ST-API-07, ST-MQTT-08, ST-MQTT-09, ST-TWIN tests in FT-DOC-55 (Batch 7). Status: NOT STARTED. Twin sync tests confirm that state follows server events and that labels are correct.

## 8. Open items

| Ref | Item |
|---|---|
| FT-DOC-13 | Digital Twin architecture (Batch 6) |
| DEC-006 | WebSocket method |
| DEC-008 | Frontend delivery |
| FT-DOC-55 | Twin synchronization tests (Batch 7) |
