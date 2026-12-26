# M11 — Real-Time Digital Twin

## Scope
Read-only farm and robot digital twin state built from M02/M04/M05/M06/M07 data: farm boundary and zones, robot position and connection state, movement state (from M06 command/control state), telemetry readings from soil and environment sensors, history points, module integration status, and an interim SSE real-time stream. 2D map and 3D canvas views in the frontend.

## Out of scope
Writing device or sensor state from the twin, position computation on the client, MQTT transport (M12), irrigation (M08), water tank (M09), battery/solar (M10), fault management (M17).

## Status
IMPLEMENTED; automated tests pass. Real-time transport is interim SSE; browser end-to-end acceptance pending.

## Limitations
- Real-time transport is interim SSE (M12 MQTT pending).
- M08, M09, M10, M12, M17 integrations are reported as `not_integrated` with honest placeholders.
- Browser real-time behaviour and physical hardware validation pending.
