# M11 Security Controls

- M01 authentication and RBAC reused (`dashboard:view` on read endpoints, `history:view` on GPS history).
- Dedicated per-user read rate limiting (`FT_DIGITAL_TWIN_RATE_LIMIT_PER_MINUTE`, default 120/min).
- Object-level authorization: farm, robot and history access is checked against the caller's accessible farms and robots; unauthorized access returns 404.
- Farmer isolation: farm list returns only own farms; operator/admin state hides unassigned robots and sensors; sensors positioned on another farm are excluded from a farm twin.
- Event stream scoping: SSE events are filtered strictly to accessible robot IDs and owner-scoped events; internal routing fields are stripped from payloads.
- The stream rejects unauthorized callers before streaming starts; malformed, duplicate and out-of-order events are skipped safely.
- Bearer token stays in the Authorization header of `fetch()`; it is never placed in the stream URL.
- The twin is read-only and never accepts client-side state edits or computed positions.
- Covered by `backend/tests/security/test_m11_digital_twin_security.py`.
