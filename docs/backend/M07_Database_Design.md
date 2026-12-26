# M07 Database Design

## Tables
- farm_boundaries (user_id FK, boundary_json, area_sqm, area_acres, status, revision)
- farm_boundary_revisions (audit history)
- farm_zones (farm_boundary_id FK, boundary_json, area, status)
- robot_locations (robot_id, device_id, message_id, lat, lon, accuracy, altitude, speed, heading, fix_quality, device_timestamp, received_at)
- sensor_positions (device_id unique, farm_boundary_id, farm_zone_id, lat, lon, accuracy, status)

## Migration
- Revision: f7a3b9c1d2e4
- Parent: e6f2c9a4b7d1
- Upgrade/downgrade/re-upgrade verified.
