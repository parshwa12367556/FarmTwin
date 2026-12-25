# M06 – Security Controls

- Authentication: M01 bearer tokens for users; device headers for device
  endpoints.
- Authorization: `movement:control` for commands; `dashboard:view` for reads;
  `history:view` for history. Object-level access via device/robot scope.
- Emergency stop reset requires administrator role and re-authentication.
- Strict schema validation with extra fields forbidden.
- Server-side speed and duration limits.
- Duplicate/replay protection and rate limiting.
- Audit logging of accepted, rejected, dispatched, timed out, cancelled,
  safety-stopped, ACK and safety events.
- Error responses do not expose secrets or internal details.
- Transport is not integrated; no fake acknowledgements.