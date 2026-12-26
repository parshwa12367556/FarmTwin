# M11 Database Design

M11 is read-only and adds no tables or migrations.

## Tables defined in the overall schema (revision `a8b4c2d9e1f3`)
- `digital_twin_states` (unique robot_id FK, farm_boundary_id FK, operational_mode, sync_status, source, state_json, revision, last_synced_at)
- `digital_twin_snapshots` (robot_id FK, revision, sync_status, state_json, reason, captured_by_user_id FK, captured_at; unique robot_id+revision)

Current M11 service reads live data from existing tables (robots, devices, farm_boundaries, farm_zones, sensor_positions, robot_locations, movement commands, soil/environment readings) and does not write the twin tables.
