# M06 – Module Specification (Robot Movement and Control)

## 1. Scope

Manual robot movement and control only: forward, backward, turn left, turn
right, stop, emergency stop and speed selection within configured safe
range. No autonomous navigation, route planning, GPS navigation or AI
movement.

## 2. Architecture

Router → Schema → Service → Repository → Database. Reuses M01 auth and M02
device mechanisms. No separate login, role, device or credential system.

## 3. Safety

- Server-generated unique command identifiers.
- Strict schema validation and server-side speed/duration limits.
- Bounded command duration and expiry.
- Duplicate/replay protection via request IDs and ACK message IDs.
- Per-user and per-robot rate limiting.
- Safe stop on timeout or communication failure.
- Emergency stop priority over ordinary commands.
- Prevention of conflicting simultaneous movement commands.
- Audit logging of control actions and failures.
- Safe handling of disconnected, inactive or unassigned robots.
- ESP32 independently enforces limits; backend checks are not sufficient.

## 4. Transport

M12 is not implemented. The default transport reports `not_integrated` and
never claims delivery or fabricates acknowledgements. Physical delivery is
marked not integrated. Old commands are rejected after expiry/reconnection.