/** Shared TypeScript contracts matching the FarmTwin FastAPI v0.7 responses. */

export type Nullable<T> = T | null;

export interface CoordinatePoint {
  latitude: number;
  longitude: number;
}

export interface UserProfile {
  id: number;
  username: string;
  email: string | null;
  full_name: string | null;
  role: string;
  permissions: string[];
  status: string;
  mfa_enabled: boolean;
}

export interface LoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: UserProfile;
}

export interface ListResponse<T> {
  items: T[];
  total: number;
  limit?: number;
  offset?: number;
  generated_at?: string;
}

export interface DataSourceStatus {
  module: string;
  status: string;
  reason?: string | null;
  last_updated?: string | null;
}

export interface DashboardSummary {
  generated_at: string;
  scope: Record<string, unknown>;
  counts: Record<string, unknown>;
  data_sources: DataSourceStatus[];
}

export interface FarmOverview {
  generated_at: string;
  farmer: Record<string, unknown>;
  farm_registry: Record<string, unknown>;
  farms: unknown[];
  total: number | null;
  access_scope: string;
}

export interface RobotOverviewItem {
  robot_uid: string;
  name: string;
  status?: string;
  operational_status?: string;
  online?: boolean;
  [key: string]: unknown;
}

export interface DeviceOverviewItem {
  device_id: string;
  name?: string;
  status?: string;
  online: boolean;
  connectivity_status?: string;
  robot_uid?: string | null;
  last_seen_at?: string | null;
  [key: string]: unknown;
}

export interface EnvironmentReading {
  device_id?: string;
  temperature_c?: number | null;
  humidity_percent?: number | null;
  rain_status?: string | null;
  freshness_status?: string;
  stale?: boolean;
  recorded_at?: string;
  [key: string]: unknown;
}

export interface EnvironmentOverview {
  generated_at: string;
  integration: Record<string, unknown>;
  latest_readings: EnvironmentReading[];
  total: number;
}

export interface SoilReading {
  device_id?: string;
  soil_moisture_percent?: number | null;
  soil_ph?: number | null;
  soil_ec?: number | null;
  freshness_status?: string;
  stale?: boolean;
  [key: string]: unknown;
}

export interface SoilOverview {
  generated_at: string;
  integration: Record<string, unknown>;
  latest_readings: SoilReading[];
  total: number;
}

export interface OverviewIntegration {
  generated_at: string;
  integration: Record<string, unknown>;
  [key: string]: unknown;
}

export interface AlertsOverviewItem {
  alert_id?: number | string;
  description?: string;
  message?: string;
  severity?: string;
  status?: string;
  [key: string]: unknown;
}

export interface AlertsOverview {
  generated_at: string;
  integrations: DataSourceStatus[];
  items: AlertsOverviewItem[];
  total: number | null;
  active_alerts: number | null;
  critical_warnings: number | null;
}

export interface ActivityItem {
  [key: string]: unknown;
}

export interface LocationOverview {
  generated_at: string;
  integration: Record<string, unknown>;
  farm_latitude: number | null;
  farm_longitude: number | null;
  farm_boundary_available: boolean;
  farm_boundary_id: number | null;
  farm_area_sqm: number | null;
  farm_area_acres: number | null;
  location_available?: boolean;
  latest_robot_location?: { latitude: number; longitude: number; [key: string]: unknown } | null;
  freshness?: string;
  zone_count?: number;
  sensor_count?: number;
  [key: string]: unknown;
}

// --- M07 Farm map ---

export interface FarmBoundary {
  farm_boundary_id: number;
  user_id: number;
  farm_name: string;
  utara_number: string | null;
  boundary: CoordinatePoint[];
  area_sqm: number | null;
  area_acres: number | null;
  status: "draft" | "verified";
  revision: number;
  verified_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface FarmZone {
  zone_id: number;
  farm_boundary_id: number;
  name: string;
  zone_type: string | null;
  crop: string | null;
  boundary: CoordinatePoint[];
  area_sqm: number | null;
  area_acres: number | null;
  status: "active" | "inactive";
  created_at: string;
  updated_at: string;
}

export interface SensorPosition {
  device_id: string;
  farm_boundary_id: number | null;
  farm_zone_id: number | null;
  latitude: number;
  longitude: number;
  accuracy_meters: number | null;
  status: "draft" | "verified";
  verified_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface RobotLocation {
  location_id: number;
  robot_uid: string;
  device_id: string;
  latitude: number;
  longitude: number;
  accuracy_meters: number | null;
  altitude_meters: number | null;
  speed_mps: number | null;
  heading_degrees: number | null;
  fix_quality: string;
  device_timestamp: string;
  received_at: string;
  freshness: string;
  age_seconds: number | null;
  robot_online?: boolean | null;
  location_status?: string | null;
}

export interface RobotMapState {
  robot_uid: string;
  name: string;
  online: boolean | null;
  location_status: string;
  latest_location: RobotLocation | null;
}

export interface FarmMapResponse {
  generated_at: string;
  farm_boundary: FarmBoundary | null;
  zones: FarmZone[];
  sensor_positions: SensorPosition[];
  latest_robot_location: RobotLocation | null;
  robot_locations_count: number;
  robots: RobotMapState[];
}

// --- M11 Digital Twin ---

export interface TwinFarmSummary {
  farm_id: number;
  owner_user_id: number;
  farm_name: string;
  utara_number: string | null;
  area_sqm: number | null;
  area_acres: number | null;
  status: string;
  revision: number;
  zone_count: number;
  robot_count: number;
  sensor_count: number;
  centroid?: CoordinatePoint | null;
  updated_at: string;
}

export interface TwinFarm {
  farm_id: number;
  farm_name: string;
  utara_number: string | null;
  boundary: CoordinatePoint[];
  area_sqm: number | null;
  area_acres: number | null;
  status: string;
  revision: number;
  verified_at: string | null;
  created_at: string;
  updated_at: string;
  centroid: CoordinatePoint | null;
}

export interface TwinZone {
  zone_id: number;
  name: string;
  zone_type: string | null;
  crop: string | null;
  status: string;
  area_sqm: number | null;
  area_acres: number | null;
  boundary: CoordinatePoint[];
  sensor_ids: string[];
}

export interface TwinComponent {
  component_id: string;
  name: string;
  category: string;
  status: string;
  source_module: string;
  details: string;
}

export interface TwinRobotGps {
  latitude: number | null;
  longitude: number | null;
  accuracy_meters: number | null;
  altitude_meters: number | null;
  speed_mps: number | null;
  heading_degrees: number | null;
  fix_quality: string | null;
  device_timestamp: string | null;
  received_at: string | null;
  age_seconds: number | null;
  freshness: string;
  location_available: boolean;
  source_module: string;
}

export interface TwinRobotSubsystems {
  pump_status: string | null;
  irrigation_status: string | null;
  irrigation_source_status: string;
  tank_level_percent: number | null;
  flow_rate_lpm: number | null;
  water_source_status: string;
  battery_percent: number | null;
  battery_voltage: number | null;
  solar_charging_status: string | null;
  power_source_status: string;
  active_fault: string | null;
  fault_source_status: string;
}

export interface TwinRobot {
  robot_uid: string;
  name: string;
  model: string | null;
  registration_status: string;
  operational_status: string;
  device_id: string | null;
  connection_status: string;
  online: boolean;
  last_communication_at: string | null;
  movement_state: string;
  direction: string | null;
  speed_percent: number | null;
  speed_mps: number | null;
  emergency_stop_active: boolean;
  obstacle_stop_active: boolean;
  control_source_module: string;
  control_workflow_note: string;
  gps: TwinRobotGps;
  subsystems: TwinRobotSubsystems;
  sensor_availability: Record<string, string>;
  components: TwinComponent[];
}

export interface TwinSensorReading {
  label: string;
  value: number | string | null;
  unit: string | null;
  freshness: string;
  recorded_at: string | null;
  source_module: string;
  source: string;
}

export interface TwinSensor {
  device_id: string;
  device_name: string;
  device_type: string;
  registration_status: string;
  associated_robot_uid: string | null;
  farm_zone_id: number | null;
  farm_zone_name: string | null;
  connection_status: string;
  online: boolean;
  last_seen_at: string | null;
  position_available: boolean;
  latitude: number | null;
  longitude: number | null;
  accuracy_meters: number | null;
  position_status: string | null;
  sensor_types: string[];
  readings: TwinSensorReading[];
  freshness: string;
  last_reading_at: string | null;
}

export interface TwinEquipment {
  equipment_id: string;
  name: string;
  category: string;
  status: string;
  source_module: string;
  details: string;
  last_updated: string | null;
}

export interface TwinModuleStatus {
  module: string;
  name: string;
  status: string;
  last_updated: string | null;
  reason: string | null;
}

export interface TwinTransport {
  mode: string;
  protocol: string;
  mqtt_integrated: boolean;
  production_realtime: boolean;
  status_label: string;
  note: string;
}

export interface TwinState {
  generated_at: string;
  event_cursor?: number;
  farm: TwinFarm;
  zones: TwinZone[];
  robots: TwinRobot[];
  sensors: TwinSensor[];
  equipment: TwinEquipment[];
  modules: TwinModuleStatus[];
  transport: TwinTransport;
}

export interface TwinFarmMeta {
  generated_at: string;
  farm: TwinFarm;
  zones: TwinZone[];
  robots_count: number;
  sensors_count: number;
  positioned_sensors_count: number;
  modules: TwinModuleStatus[];
  transport: TwinTransport;
  equipment: TwinEquipment[];
}

export type Selection =
  | { kind: "farm"; id: string | number; data: TwinFarm }
  | { kind: "zone"; id: string | number; data: TwinZone }
  | { kind: "sensor"; id: string | number; data: TwinSensor }
  | { kind: "robot"; id: string | number; data: TwinRobot }
  | { kind: "component"; id: string | number; data: { name: string; status: string; source_module: string; details: string; robot: TwinRobot } };

export interface TwinLayers {
  zones: boolean;
  sensors: boolean;
  robots: boolean;
  history: boolean;
}

// --- M08-M22 Operations ---

export interface GenericRecord {
  [key: string]: unknown;
}

export interface IntegrationStatus {
  generated_at: string;
  checks: Record<string, GenericRecord | string | boolean>;
}

export interface SettingsResponse {
  items: GenericRecord[];
  total: number;
}
