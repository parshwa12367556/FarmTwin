import type {
  ActivityItem,
  AlertsOverview,
  CoordinatePoint,
  DashboardSummary,
  DeviceOverviewItem,
  EnvironmentOverview,
  FarmBoundary,
  FarmMapResponse,
  FarmOverview,
  FarmZone,
  GenericRecord,
  IntegrationStatus,
  ListResponse,
  LocationOverview,
  LoginResponse,
  OverviewIntegration,
  RobotLocation,
  RobotOverviewItem,
  SensorPosition,
  SettingsResponse,
  SoilOverview,
  TwinFarmMeta,
  TwinFarmSummary,
  TwinState,
  UserProfile,
} from "./types";

const ACCESS_KEY = "ft_token";
const REFRESH_KEY = "ft_refresh_token";

export class ApiError extends Error {
  status: number;
  code: string | null;
  constructor(status: number, message: string, code: string | null = null) {
    super(message);
    this.status = status;
    this.code = code;
    this.name = "ApiError";
  }
}

export function getAccessToken(): string | null {
  return sessionStorage.getItem(ACCESS_KEY);
}

export function getRefreshToken(): string | null {
  return sessionStorage.getItem(REFRESH_KEY);
}

export function setSession(access: string, refresh: string): void {
  sessionStorage.setItem(ACCESS_KEY, access);
  sessionStorage.setItem(REFRESH_KEY, refresh);
}

export function updateAccessToken(access: string): void {
  sessionStorage.setItem(ACCESS_KEY, access);
}

const DEVICE_SECRETS_KEY = "ft_device_secrets";

export function clearSession(): void {
  sessionStorage.removeItem(ACCESS_KEY);
  sessionStorage.removeItem(REFRESH_KEY);
  sessionStorage.removeItem(DEVICE_SECRETS_KEY);
}

/** Device secrets live only in the current browser session (never in source or localStorage). */
export function saveDeviceSecret(deviceId: string, secret: string): void {
  try {
    const all = JSON.parse(sessionStorage.getItem(DEVICE_SECRETS_KEY) || "{}") as Record<string, string>;
    all[deviceId] = secret;
    sessionStorage.setItem(DEVICE_SECRETS_KEY, JSON.stringify(all));
  } catch { /* ignore storage errors */ }
}

export function getDeviceSecret(deviceId: string): string {
  try {
    const all = JSON.parse(sessionStorage.getItem(DEVICE_SECRETS_KEY) || "{}") as Record<string, string>;
    return all[deviceId] || "";
  } catch {
    return "";
  }
}

function query(params: Record<string, string | number | null | undefined> = {}): string {
  const q = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== null && v !== undefined && v !== "") q.set(k, String(v));
  });
  const s = q.toString();
  return s ? `?${s}` : "";
}

let onUnauthorized: (() => void) | null = null;
export function setUnauthorizedHandler(fn: (() => void) | null): void {
  onUnauthorized = fn;
}

async function parseBody(res: Response): Promise<unknown> {
  const text = await res.text();
  if (!text) return {};
  try {
    return JSON.parse(text);
  } catch {
    return { raw: text };
  }
}

function errorMessage(body: unknown, fallback: string): string {
  if (body && typeof body === "object") {
    const obj = body as Record<string, unknown>;
    if (typeof obj.error === "string") {
      const errs = Array.isArray(obj.errors) ? obj.errors : [];
      const details = errs
        .map((e) => (e && typeof e === "object" ? String((e as Record<string, unknown>).message ?? "") : ""))
        .filter(Boolean)
        .join("; ");
      return details ? `${obj.error}: ${details}` : obj.error;
    }
    if (typeof obj.detail === "string") return obj.detail;
  }
  return fallback;
}

function errorCode(body: unknown): string | null {
  if (!body || typeof body !== "object") return null;
  const obj = body as Record<string, unknown>;
  const code = obj.error_code ?? obj.error;
  return typeof code === "string" && code ? code : null;
}

let refreshInFlight: Promise<string | null> | null = null;
async function tryRefresh(): Promise<string | null> {
  const refresh = getRefreshToken();
  if (!refresh) return null;
  if (refreshInFlight) return refreshInFlight;
  refreshInFlight = (async () => {
    try {
      const res = await fetch("/api/v1/auth/refresh", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: refresh }),
      });
      if (!res.ok) return null;
      const body = (await parseBody(res)) as Partial<LoginResponse>;
      if (!body.access_token) return null;
      updateAccessToken(body.access_token);
      if (body.refresh_token) setSession(body.access_token, body.refresh_token);
      return body.access_token;
    } catch {
      return null;
    } finally {
      refreshInFlight = null;
    }
  })();
  return refreshInFlight;
}

export interface ApiOptions extends RequestInit {
  /** Device-authenticated ingestion endpoints use X-Device-Id / X-Device-Secret instead of a user bearer token. */
  deviceAuth?: { deviceId: string; deviceSecret: string };
}

export async function request<T>(
  path: string,
  options: ApiOptions = {},
  allowNotFound = false,
): Promise<T> {
  const { deviceAuth, ...init } = options;
  const headers = new Headers(init.headers || {});
  if (init.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (deviceAuth) {
    headers.set("X-Device-Id", deviceAuth.deviceId);
    headers.set("X-Device-Secret", deviceAuth.deviceSecret);
  } else {
    const t = getAccessToken();
    if (t) headers.set("Authorization", `Bearer ${t}`);
  }

  const doFetch = () => fetch(`/api/v1${path}`, { ...init, headers });
  let res = await doFetch();
  if (!deviceAuth && res.status === 401 && !path.startsWith("/auth/")) {
    const newToken = await tryRefresh();
    if (newToken) {
      headers.set("Authorization", `Bearer ${newToken}`);
      res = await doFetch();
    }
  }
  if (res.status === 401) {
    const deviceChallenge = res.headers.get("www-authenticate")?.toLowerCase().includes("device") || !!deviceAuth;
    if (!deviceChallenge) {
      clearSession();
      onUnauthorized?.();
      throw new ApiError(401, "unauthorized");
    }
    const body = await parseBody(res);
    throw new ApiError(
      401,
      errorMessage(body, "Invalid device credentials (X-Device-Id / X-Device-Secret)"),
      errorCode(body) ?? "invalid_device_credentials",
    );
  }
  if (allowNotFound && res.status === 404) {
    return null as T;
  }
  if (!res.ok) {
    const body = await parseBody(res);
    throw new ApiError(res.status, errorMessage(body, `HTTP ${res.status}`), errorCode(body));
  }
  return (await parseBody(res)) as T;
}

const devicePost = <T>(path: string, body: GenericRecord | undefined, deviceId: string, deviceSecret: string) =>
  request<T>(path, {
    method: "POST",
    body: body ? JSON.stringify(body) : undefined,
    deviceAuth: { deviceId, deviceSecret },
  });

/** SSE subscription with Authorization header and Last-Event-ID resume. */
export function subscribeSse(
  path: string,
  handlers: {
    onSnapshot?: (payload: GenericRecord) => void;
    onSync?: (payload: GenericRecord) => void;
    onEvent?: (eventType: string, payload: GenericRecord) => void;
    onStatus?: (status: "connecting" | "connected" | "reconnecting" | "disconnected" | "fault", label: string) => void;
    onFatal?: (message: string) => void;
    onAuthError?: () => void;
  },
): () => void {
  const controller = new AbortController();
  let lastEventId: number | null = null;
  let closed = false;
  let reconnectTimer: number | null = null;

  async function connect(): Promise<void> {
    if (closed) return;
    const t = getAccessToken();
    if (!t) {
      handlers.onStatus?.("disconnected", "Not authenticated");
      return;
    }
    const headers: Record<string, string> = {
      Accept: "text/event-stream",
      Authorization: `Bearer ${t}`,
    };
    if (lastEventId !== null) headers["Last-Event-ID"] = String(lastEventId);
    handlers.onStatus?.("connecting", "Connecting to live stream…");
    try {
      const res = await fetch(`/api/v1${path}`, { method: "GET", headers, signal: controller.signal });
      if (res.status === 401) {
        const fresh = await tryRefresh();
        if (fresh) {
          handlers.onStatus?.("reconnecting", "Session refreshed; reconnecting…");
          reconnectTimer = window.setTimeout(connect, 300);
          return;
        }
        clearSession();
        handlers.onStatus?.("disconnected", "Unauthorized");
        handlers.onAuthError?.();
        return;
      }
      if (res.status === 403 || res.status === 404) {
        closed = true;
        handlers.onStatus?.("fault", "Stream not accessible");
        handlers.onFatal?.(`Live stream unavailable (HTTP ${res.status})`);
        return;
      }
      if (!res.ok || !res.body) throw new Error(`SSE HTTP ${res.status}`);
      handlers.onStatus?.("connected", "Live (interim SSE — M12 MQTT pending)");

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      while (!closed) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const blocks = buffer.split("\n\n");
        buffer = blocks.pop() || "";
        for (const block of blocks) {
          if (!block.trim() || block.startsWith(":")) continue;
          let eventType = "message";
          let eventId: string | null = null;
          const dataLines: string[] = [];
          for (const line of block.split("\n")) {
            if (line.startsWith("event:")) eventType = line.slice(6).trim();
            else if (line.startsWith("id:")) eventId = line.slice(3).trim();
            else if (line.startsWith("data:")) dataLines.push(line.slice(5).trim());
          }
          if (!dataLines.length) continue;
          let parsed: GenericRecord;
          try {
            parsed = JSON.parse(dataLines.join("\n")) as GenericRecord;
          } catch {
            continue;
          }
          const numId = eventId !== null && /^\d+$/.test(eventId) ? parseInt(eventId, 10) : null;
          if (numId !== null) {
            if (eventType !== "snapshot" && lastEventId !== null && numId <= lastEventId) continue;
            lastEventId = numId;
          }
          if (eventType === "snapshot") handlers.onSnapshot?.(parsed);
          else if (eventType === "sync") handlers.onSync?.(parsed);
          else handlers.onEvent?.(eventType, parsed);
        }
      }
    } catch {
      if (closed || controller.signal.aborted) return;
      handlers.onStatus?.("reconnecting", "Stream interrupted; reconnecting…");
    }
    if (!closed) reconnectTimer = window.setTimeout(connect, 3000);
  }

  void connect();
  return () => {
    closed = true;
    if (reconnectTimer !== null) window.clearTimeout(reconnectTimer);
    controller.abort();
    handlers.onStatus?.("disconnected", "Disconnected");
  };
}

export const api = {
  // Auth
  login: (username: string, password: string, mfaCode?: string) =>
    request<LoginResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password, ...(mfaCode ? { mfa_code: mfaCode } : {}) }),
    }),
  me: () => request<UserProfile>("/auth/me"),
  logout: () => request<GenericRecord>("/auth/logout", { method: "POST" }),
  forgotPassword: (username: string) =>
    request<{ message: string; reset_token?: string | null }>("/auth/password/forgot", {
      method: "POST", body: JSON.stringify({ username }),
    }),
  resetPassword: (token: string, new_password: string) =>
    request<GenericRecord>("/auth/password/reset", {
      method: "POST", body: JSON.stringify({ token, new_password }),
    }),
  changePassword: (current_password: string, new_password: string) =>
    request<GenericRecord>("/auth/password/change", {
      method: "POST", body: JSON.stringify({ current_password, new_password }),
    }),
  sessions: () => request<ListResponse<GenericRecord>>("/auth/sessions"),
  revokeSession: (sessionId: string) =>
    request<GenericRecord>(`/auth/sessions/${encodeURIComponent(sessionId)}`, { method: "DELETE" }),
  mfaEnroll: () => request<GenericRecord>("/auth/mfa/enroll", { method: "POST" }),
  mfaVerify: (code: string) => request<GenericRecord>("/auth/mfa/verify", { method: "POST", body: JSON.stringify({ code }) }),
  mfaDisable: (current_password: string, code: string) =>
    request<GenericRecord>("/auth/mfa/disable", { method: "POST", body: JSON.stringify({ current_password, code }) }),

  // M03 Dashboard
  summary: () => request<DashboardSummary>("/dashboard/summary"),
  farmOverview: () => request<FarmOverview>("/dashboard/farm-overview"),
  robotOverview: (limit = 50) => request<ListResponse<RobotOverviewItem>>(`/dashboard/robot-overview${query({ limit })}`),
  deviceOverview: (limit = 50) => request<ListResponse<DeviceOverviewItem>>(`/dashboard/device-overview${query({ limit })}`),
  soilOverview: () => request<SoilOverview>("/dashboard/soil-overview"),
  envOverview: () => request<EnvironmentOverview>("/dashboard/environment-overview"),
  irrigationOverview: () => request<OverviewIntegration>("/dashboard/irrigation-overview"),
  waterOverview: () => request<OverviewIntegration>("/dashboard/water-overview"),
  powerOverview: () => request<OverviewIntegration>("/dashboard/power-overview"),
  locationOverview: () => request<LocationOverview>("/dashboard/location-overview"),
  alertsOverview: () => request<AlertsOverview>("/dashboard/alerts-overview"),
  recentActivities: (limit = 10) => request<ListResponse<ActivityItem>>(`/dashboard/recent-activities${query({ limit })}`),

  // M07 Map & setup
  farmMap: () => request<FarmMapResponse>("/farms/map"),
  farmBoundary: () => request<FarmBoundary | null>("/farms/boundary", {}, true),
  farmBoundaryRevisions: () => request<FarmBoundary[]>("/farms/boundary/revisions"),
  createBoundary: (body: { farm_name: string; boundary: CoordinatePoint[]; utara_number?: string | null; change_reason?: string | null }) =>
    request<FarmBoundary>("/farms/boundary", { method: "POST", body: JSON.stringify(body) }),
  updateBoundary: (body: { farm_name?: string; boundary?: CoordinatePoint[]; utara_number?: string | null; change_reason?: string | null }) =>
    request<FarmBoundary>("/farms/boundary", { method: "PATCH", body: JSON.stringify(body) }),
  verifyBoundary: (current_password: string) =>
    request<FarmBoundary>("/farms/boundary/verify", { method: "POST", body: JSON.stringify({ current_password }) }),
  deleteBoundary: () => request<GenericRecord>("/farms/boundary", { method: "DELETE" }),
  farmZones: () => request<FarmZone[]>("/farms/zones"),
  createZone: (body: { name: string; boundary: CoordinatePoint[]; zone_type?: string | null; crop?: string | null }) =>
    request<FarmZone>("/farms/zones", { method: "POST", body: JSON.stringify(body) }),
  updateZone: (zoneId: number, body: { name?: string; zone_type?: string | null; crop?: string | null; status?: string; boundary?: CoordinatePoint[] }) =>
    request<FarmZone>(`/farms/zones/${zoneId}`, { method: "PATCH", body: JSON.stringify(body) }),
  deleteZone: (zoneId: number) => request<FarmZone>(`/farms/zones/${zoneId}`, { method: "DELETE" }),
  farmPositions: () => request<SensorPosition[]>("/farms/positions"),
  upsertSensorPosition: (deviceId: string, body: { latitude: number; longitude: number; accuracy_meters?: number | null; farm_zone_id?: number | null; verify?: boolean; current_password?: string | null }) =>
    request<SensorPosition>(`/devices/${encodeURIComponent(deviceId)}/position`, { method: "PUT", body: JSON.stringify(body) }),
  robotLocations: (robotUid: string, limit = 100) =>
    request<ListResponse<RobotLocation>>(`/robots/${encodeURIComponent(robotUid)}/locations${query({ limit })}`),
  streamFarmLocations: (handlers: Parameters<typeof subscribeSse>[1]) => subscribeSse("/farms/location/stream", handlers),

  // M02 registry setup
  robots: (limit = 100) => request<ListResponse<GenericRecord>>(`/robots${query({ limit })}`),
  devices: (limit = 100) => request<ListResponse<GenericRecord>>(`/devices${query({ limit })}`),
  createRobot: (body: { name: string; model?: string; description?: string; current_password: string }) =>
    request<GenericRecord>("/robots", { method: "POST", body: JSON.stringify(body) }),
  createDevice: (body: { name: string; device_type?: "rover" | "simulator"; robot_uid?: string; firmware_version?: string; current_password: string }) =>
    request<GenericRecord>("/devices", { method: "POST", body: JSON.stringify(body) }),
  rotateDeviceCredential: (deviceId: string, current_password: string) =>
    request<GenericRecord>(`/devices/${encodeURIComponent(deviceId)}/credentials/rotate`, { method: "POST", body: JSON.stringify({ current_password }) }),
  heartbeat: (deviceId: string, deviceSecret: string, body: GenericRecord) =>
    devicePost<GenericRecord>(`/devices/${encodeURIComponent(deviceId)}/heartbeat`, body, deviceId, deviceSecret),
  ingestSoil: (deviceId: string, deviceSecret: string, body: GenericRecord) =>
    devicePost<GenericRecord>(`/devices/${encodeURIComponent(deviceId)}/soil-telemetry`, body, deviceId, deviceSecret),
  ingestEnvironment: (deviceId: string, deviceSecret: string, body: GenericRecord) =>
    devicePost<GenericRecord>(`/devices/${encodeURIComponent(deviceId)}/environment-telemetry`, body, deviceId, deviceSecret),
  ingestLocation: (deviceId: string, deviceSecret: string, body: GenericRecord) =>
    devicePost<GenericRecord>(`/devices/${encodeURIComponent(deviceId)}/location`, body, deviceId, deviceSecret),
  submitMovementCommand: (deviceId: string, deviceSecret: string, body: GenericRecord) =>
    devicePost<GenericRecord>(`/devices/${encodeURIComponent(deviceId)}/movement-commands`, body, deviceId, deviceSecret),
  movementStop: (deviceId: string, deviceSecret: string, body: GenericRecord = {}) =>
    devicePost<GenericRecord>(`/devices/${encodeURIComponent(deviceId)}/movement-stop`, body, deviceId, deviceSecret),
  emergencyStop: (deviceId: string) =>
    request<GenericRecord>(`/devices/${encodeURIComponent(deviceId)}/emergency-stop`, { method: "POST" }),
  emergencyStopReset: (deviceId: string, currentPassword: string, reason?: string) =>
    request<GenericRecord>(`/devices/${encodeURIComponent(deviceId)}/emergency-stop/reset`, {
      method: "POST",
      body: JSON.stringify({ current_password: currentPassword, ...(reason ? { reason } : {}) }),
    }),
  deviceSoilReadings: (deviceId: string, limit = 20) =>
    request<ListResponse<GenericRecord>>(`/devices/${encodeURIComponent(deviceId)}/soil/readings${query({ limit })}`),
  deviceEnvironmentReadings: (deviceId: string, limit = 20) =>
    request<ListResponse<GenericRecord>>(`/devices/${encodeURIComponent(deviceId)}/environment/readings${query({ limit })}`),

  // M11 Digital Twin
  twinFarms: () => request<ListResponse<TwinFarmSummary>>("/digital-twin/farms"),
  twinFarmMeta: (farmId: number) => request<TwinFarmMeta>(`/digital-twin/farms/${farmId}`),
  twinFarmState: (farmId: number) => request<TwinState>(`/digital-twin/farms/${farmId}/state`),
  twinRobot: (robotUid: string) => request<GenericRecord>(`/digital-twin/robots/${encodeURIComponent(robotUid)}`),
  twinFarmSensors: (farmId: number, limit = 50) => request<ListResponse<unknown>>(`/digital-twin/farms/${farmId}/sensors${query({ limit })}`),
  twinFarmHistory: (farmId: number, limit = 100) => request<ListResponse<RobotLocation>>(`/digital-twin/farms/${farmId}/history${query({ limit })}`),
  streamTwinFarm: (farmId: number, handlers: Parameters<typeof subscribeSse>[1]) =>
    subscribeSse(`/digital-twin/farms/${farmId}/stream`, handlers),

  // M08 Irrigation
  irrigationEvents: (deviceId: string, limit = 50) => request<ListResponse<GenericRecord>>(`/irrigation/devices/${encodeURIComponent(deviceId)}/events${query({ limit })}`),
  createIrrigationEvent: (deviceId: string, body: GenericRecord) => request<GenericRecord>(`/irrigation/devices/${encodeURIComponent(deviceId)}/events`, { method: "POST", body: JSON.stringify(body) }),
  irrigationSchedules: (deviceId: string) => request<ListResponse<GenericRecord>>(`/irrigation/devices/${encodeURIComponent(deviceId)}/schedules`),
  createIrrigationSchedule: (deviceId: string, body: GenericRecord) => request<GenericRecord>(`/irrigation/devices/${encodeURIComponent(deviceId)}/schedules`, { method: "POST", body: JSON.stringify(body) }),

  // M09 Water
  waterLatest: (deviceId: string) => request<GenericRecord>(`/water/devices/${encodeURIComponent(deviceId)}/latest`, {}, true),
  ingestTankReading: (deviceId: string, body: GenericRecord) => request<GenericRecord>(`/water/devices/${encodeURIComponent(deviceId)}/tank-readings`, { method: "POST", body: JSON.stringify(body) }),
  ingestFlowReading: (deviceId: string, body: GenericRecord) => request<GenericRecord>(`/water/devices/${encodeURIComponent(deviceId)}/flow-readings`, { method: "POST", body: JSON.stringify(body) }),

  // M10 Power
  powerLatest: (deviceId: string) => request<GenericRecord>(`/power/devices/${encodeURIComponent(deviceId)}/latest`, {}, true),
  ingestPowerReading: (deviceId: string, body: GenericRecord) => request<GenericRecord>(`/power/devices/${encodeURIComponent(deviceId)}/readings`, { method: "POST", body: JSON.stringify(body) }),

  // M12 IoT
  iotMessages: (limit = 50) => request<ListResponse<GenericRecord>>(`/iot/messages${query({ limit })}`),
  iotBroker: () => request<{ items: GenericRecord[] }>("/iot/broker"),

  // M13 Alerts
  alerts: (limit = 50) => request<ListResponse<GenericRecord>>(`/alerts${query({ limit })}`),
  createAlert: (body: GenericRecord) => request<GenericRecord>("/alerts", { method: "POST", body: JSON.stringify(body) }),
  updateAlert: (alertId: number | string, status: string) => request<GenericRecord>(`/alerts/${encodeURIComponent(String(alertId))}`, { method: "PATCH", body: JSON.stringify({ status }) }),
  alertRules: () => request<ListResponse<GenericRecord>>("/alerts/rules"),
  createAlertRule: (body: GenericRecord) => request<GenericRecord>("/alerts/rules", { method: "POST", body: JSON.stringify(body) }),
  updateAlertRule: (ruleId: number | string, body: GenericRecord) => request<GenericRecord>(`/alerts/rules/${encodeURIComponent(String(ruleId))}`, { method: "PATCH", body: JSON.stringify(body) }),
  deleteAlertRule: (ruleId: number | string) => request<GenericRecord>(`/alerts/rules/${encodeURIComponent(String(ruleId))}`, { method: "DELETE" }),
  notifications: () => request<ListResponse<GenericRecord>>("/notifications"),
  markNotificationRead: (id: number | string) => request<GenericRecord>(`/notifications/${encodeURIComponent(String(id))}/read`, { method: "PATCH" }),

  // M17 Safety
  faults: () => request<ListResponse<GenericRecord>>("/safety/faults"),
  createFault: (body: GenericRecord) => request<GenericRecord>("/safety/faults", { method: "POST", body: JSON.stringify(body) }),
  resolveFault: (faultId: number | string, resolutionNote: string) =>
    request<GenericRecord>(`/safety/faults/${encodeURIComponent(String(faultId))}/resolve`, { method: "POST", body: JSON.stringify({ resolution_note: resolutionNote }) }),

  // M14 Analytics
  analyticsAggregates: () => request<ListResponse<GenericRecord>>("/analytics/aggregates"),
  rebuildAnalytics: () => request<GenericRecord>("/analytics/aggregates/rebuild", { method: "POST" }),
  retentionPolicies: () => request<ListResponse<GenericRecord>>("/analytics/retention"),
  updateRetentionPolicy: (tableName: string, body: GenericRecord) =>
    request<GenericRecord>(`/analytics/retention/${encodeURIComponent(tableName)}`, { method: "PUT", body: JSON.stringify(body) }),

  // M15 Reports
  createReport: (body: GenericRecord) => request<GenericRecord>("/reports", { method: "POST", body: JSON.stringify(body) }),
  reports: () => request<ListResponse<GenericRecord>>("/reports"),
  downloadReport: async (reportUid: string): Promise<Blob> => {
    const url = `/api/v1/reports/${encodeURIComponent(reportUid)}/download`;
    const headers = new Headers();
    const t = getAccessToken();
    if (t) headers.set("Authorization", `Bearer ${t}`);
    let res = await fetch(url, { headers });
    if (res.status === 401) {
      const newToken = await tryRefresh();
      if (newToken) {
        headers.set("Authorization", `Bearer ${newToken}`);
        res = await fetch(url, { headers });
      }
    }
    if (res.status === 401) {
      clearSession();
      onUnauthorized?.();
      throw new ApiError(401, "unauthorized");
    }
    if (!res.ok) {
      const body = await parseBody(res);
      throw new ApiError(res.status, errorMessage(body, `HTTP ${res.status}`), errorCode(body));
    }
    return res.blob();
  },

  // M16 Settings
  systemSettings: () => request<SettingsResponse>("/settings/system"),
  updateSystemSetting: (key: string, body: GenericRecord) =>
    request<GenericRecord>(`/settings/system/${encodeURIComponent(key)}`, { method: "PUT", body: JSON.stringify(body) }),
  userSettings: () => request<SettingsResponse>("/settings/user"),
  updateUserSetting: (key: string, body: GenericRecord) =>
    request<GenericRecord>(`/settings/user/${encodeURIComponent(key)}`, { method: "PUT", body: JSON.stringify(body) }),

  // M18 Integration
  integrationStatus: () => request<IntegrationStatus>("/integration/status"),
  integrationSelfTest: () => request<GenericRecord>("/integration/self-test", { method: "POST" }),

  // M19-M22 AI
  aiModels: () => request<ListResponse<GenericRecord>>("/ai/models"),
  aiInferences: () => request<ListResponse<GenericRecord>>("/ai/inferences"),
  createAiInference: (body: GenericRecord) => request<GenericRecord>("/ai/inferences", { method: "POST", body: JSON.stringify(body) }),
  aiAdvisories: () => request<ListResponse<GenericRecord>>("/ai/advisories"),
  createAiAdvisory: (body: GenericRecord) => request<GenericRecord>("/ai/advisories", { method: "POST", body: JSON.stringify(body) }),
  createAiModel: (body: GenericRecord) => request<GenericRecord>("/ai/models", { method: "POST", body: JSON.stringify(body) }),

  // FM01 Users, roles, permissions
  users: (limit = 100) => request<ListResponse<GenericRecord>>(`/users${query({ limit })}`),
  createUser: (body: GenericRecord) => request<GenericRecord>("/users", { method: "POST", body: JSON.stringify(body) }),
  updateUser: (userId: number | string, body: GenericRecord) =>
    request<GenericRecord>(`/users/${encodeURIComponent(String(userId))}`, { method: "PATCH", body: JSON.stringify(body) }),
  updateUserStatus: (userId: number | string, body: GenericRecord) =>
    request<GenericRecord>(`/users/${encodeURIComponent(String(userId))}/status`, { method: "PATCH", body: JSON.stringify(body) }),
  deleteUser: (userId: number | string) =>
    request<GenericRecord>(`/users/${encodeURIComponent(String(userId))}`, { method: "DELETE" }),
  roles: () => request<ListResponse<GenericRecord>>("/roles"),
  createRole: (body: GenericRecord) => request<GenericRecord>("/roles", { method: "POST", body: JSON.stringify(body) }),
  updateRole: (roleId: number | string, body: GenericRecord) =>
    request<GenericRecord>(`/roles/${encodeURIComponent(String(roleId))}`, { method: "PATCH", body: JSON.stringify(body) }),
  rolePermissions: (roleId: number | string) =>
    request<GenericRecord>(`/roles/${encodeURIComponent(String(roleId))}/permissions`),
  setRolePermissions: (roleId: number | string, body: GenericRecord) =>
    request<GenericRecord>(`/roles/${encodeURIComponent(String(roleId))}/permissions`, { method: "PUT", body: JSON.stringify(body) }),
  permissions: () => request<ListResponse<GenericRecord>>("/permissions"),

  // FM02 Robots & devices extended
  robot: (robotUid: string) => request<GenericRecord>(`/robots/${encodeURIComponent(robotUid)}`),
  updateRobotStatus: (robotUid: string, body: GenericRecord) =>
    request<GenericRecord>(`/robots/${encodeURIComponent(robotUid)}/status`, { method: "PATCH", body: JSON.stringify(body) }),
  updateRobotOperationalStatus: (robotUid: string, body: GenericRecord) =>
    request<GenericRecord>(`/robots/${encodeURIComponent(robotUid)}/operational-status`, { method: "PATCH", body: JSON.stringify(body) }),
  robotUsers: (robotUid: string) => request<ListResponse<GenericRecord>>(`/robots/${encodeURIComponent(robotUid)}/users`),
  assignRobotUser: (robotUid: string, body: GenericRecord) =>
    request<GenericRecord>(`/robots/${encodeURIComponent(robotUid)}/users`, { method: "POST", body: JSON.stringify(body) }),
  removeRobotUser: (robotUid: string, userId: number | string, body: GenericRecord) =>
    request<GenericRecord>(`/robots/${encodeURIComponent(robotUid)}/users/${encodeURIComponent(String(userId))}`, { method: "DELETE", body: JSON.stringify(body) }),
  device: (deviceId: string) => request<GenericRecord>(`/devices/${encodeURIComponent(deviceId)}`),
  updateDevice: (deviceId: string, body: GenericRecord) =>
    request<GenericRecord>(`/devices/${encodeURIComponent(deviceId)}`, { method: "PATCH", body: JSON.stringify(body) }),
  updateDeviceStatus: (deviceId: string, body: GenericRecord) =>
    request<GenericRecord>(`/devices/${encodeURIComponent(deviceId)}/status`, { method: "PATCH", body: JSON.stringify(body) }),
  deviceAssociations: (deviceId: string) => request<ListResponse<GenericRecord>>(`/devices/${encodeURIComponent(deviceId)}/associations`),
  associateDevice: (deviceId: string, body: GenericRecord) =>
    request<GenericRecord>(`/devices/${encodeURIComponent(deviceId)}/associate`, { method: "POST", body: JSON.stringify(body) }),
  disassociateDevice: (deviceId: string) =>
    request<GenericRecord>(`/devices/${encodeURIComponent(deviceId)}/association`, { method: "DELETE" }),
  deviceCredentials: (deviceId: string) => request<ListResponse<GenericRecord>>(`/devices/${encodeURIComponent(deviceId)}/credentials`),
  revokeDeviceCredential: (deviceId: string, body: GenericRecord) =>
    request<GenericRecord>(`/devices/${encodeURIComponent(deviceId)}/credentials/revoke`, { method: "POST", body: JSON.stringify(body) }),
  heartbeats: (deviceId: string, limit = 50) =>
    request<ListResponse<GenericRecord>>(`/devices/${encodeURIComponent(deviceId)}/heartbeats${query({ limit })}`),
  controlState: (deviceId: string) => request<GenericRecord>(`/devices/${encodeURIComponent(deviceId)}/control-state`),
  robotMovementCommands: (robotUid: string, limit = 50) =>
    request<ListResponse<GenericRecord>>(`/robots/${encodeURIComponent(robotUid)}/movement-commands${query({ limit })}`),

  // FM04 Soil
  soilLatest: (limit = 50) => request<ListResponse<GenericRecord>>(`/soil/latest${query({ limit })}`),
  soilHistory: (deviceId: string, limit = 100) =>
    request<ListResponse<GenericRecord>>(`/devices/${encodeURIComponent(deviceId)}/soil/readings${query({ limit })}`),
  soilThresholds: (deviceId: string) => request<GenericRecord>(`/devices/${encodeURIComponent(deviceId)}/soil/thresholds`),
  updateSoilThresholds: (deviceId: string, body: GenericRecord) =>
    request<GenericRecord>(`/devices/${encodeURIComponent(deviceId)}/soil/thresholds`, { method: "PUT", body: JSON.stringify(body) }),
  soilCalibration: (deviceId: string) => request<GenericRecord>(`/devices/${encodeURIComponent(deviceId)}/soil/calibration`),
  updateSoilCalibration: (deviceId: string, body: GenericRecord) =>
    request<GenericRecord>(`/devices/${encodeURIComponent(deviceId)}/soil/calibration`, { method: "POST", body: JSON.stringify(body) }),
  cropProfiles: () => request<ListResponse<GenericRecord>>("/soil/crop-profiles"),
  updateCropProfileThresholds: (cropCode: string, body: GenericRecord) =>
    request<GenericRecord>(`/soil/crop-profiles/${encodeURIComponent(cropCode)}/thresholds`, { method: "PUT", body: JSON.stringify(body) }),

  // FM05 Environment
  environmentLatest: (limit = 50) => request<ListResponse<GenericRecord>>(`/environment/latest${query({ limit })}`),
  environmentHistory: (deviceId: string, limit = 100) =>
    request<ListResponse<GenericRecord>>(`/devices/${encodeURIComponent(deviceId)}/environment/readings${query({ limit })}`),
  environmentThresholds: (deviceId: string) => request<GenericRecord>(`/devices/${encodeURIComponent(deviceId)}/environment/thresholds`),
  updateEnvironmentThresholds: (deviceId: string, body: GenericRecord) =>
    request<GenericRecord>(`/devices/${encodeURIComponent(deviceId)}/environment/thresholds`, { method: "PUT", body: JSON.stringify(body) }),

  // FM07 GPS
  robotLocation: (robotUid: string) => request<GenericRecord>(`/robots/${encodeURIComponent(robotUid)}/location`, {}, true),

  // FM08 Irrigation settings
  irrigationSettings: (deviceId: string) => request<GenericRecord>(`/irrigation/devices/${encodeURIComponent(deviceId)}/settings`),
  updateIrrigationSettings: (deviceId: string, body: GenericRecord) =>
    request<GenericRecord>(`/irrigation/devices/${encodeURIComponent(deviceId)}/settings`, { method: "PUT", body: JSON.stringify(body) }),

  // FM09 Water thresholds
  updateWaterThresholds: (deviceId: string, body: GenericRecord) =>
    request<GenericRecord>(`/water/devices/${encodeURIComponent(deviceId)}/thresholds`, { method: "PUT", body: JSON.stringify(body) }),

  // FM10 Power thresholds
  updatePowerThresholds: (deviceId: string, body: GenericRecord) =>
    request<GenericRecord>(`/power/devices/${encodeURIComponent(deviceId)}/thresholds`, { method: "PUT", body: JSON.stringify(body) }),
};
