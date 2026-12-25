# M06 – Technical Architecture

## 1. Layers

- Router: `app/modules/m06_movement/router.py`
- Schema: `app/schemas/movement.py`
- Service: `app/services/movement_service.py`
- Transport: `app/services/movement_transport.py`
- Repository: `app/repositories/movement_repo.py`
- Models: `app/models/movement.py`

## 2. Data Flow

1. User authenticates with M01 and holds `movement:control`.
2. Service verifies robot/device association, active status, online state,
   emergency/obstacle stop state, configured limits and rate limits.
3. Command is stored as `accepted`.
4. Transport adapter is invoked; default adapter reports `not_integrated`.
5. Lazy `reconcile_scope` marks expired or unacknowledged commands
   `timed_out` and queues a safety stop.
6. Device ACKs update command status through the authenticated device path.

## 3. Transport Boundary

`MovementCommandTransport` protocol. Default `NotIntegratedTransport`. Future
M12 adapter must publish to `farmtwin/v1/{device_id}/cmd` and report
delivery only after broker acceptance. ACKs must arrive via the
authenticated ACK path.