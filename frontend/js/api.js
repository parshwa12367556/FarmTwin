// FarmTwin API client. Uses M01 bearer token auth.
const API_BASE = window.FARMTWIN_API_BASE ||
  (window.location.protocol === "https:" ? "/api/v1" : "http://127.0.0.1:8000/api/v1");

function token() { return sessionStorage.getItem("ft_token"); }
function setToken(t) { sessionStorage.setItem("ft_token", t); }
function clearToken() { sessionStorage.removeItem("ft_token"); }

async function request(path, options = {}) {
  const headers = Object.assign({ "Content-Type": "application/json" }, options.headers || {});
  const t = token();
  if (t) headers["Authorization"] = "Bearer " + t;
  const res = await fetch(API_BASE + path, Object.assign({}, options, { headers }));
  if (res.status === 401) { clearToken(); throw new Error("unauthorized"); }
  if (!res.ok) {
    let body = "";
    try { body = await res.text(); } catch (_e) {}
    throw new Error(res.status + " " + body);
  }
  return res.json();
}

function _buildQuery(params = {}) {
  const q = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== null && v !== undefined && v !== "") q.set(k, String(v));
  });
  const s = q.toString();
  return s ? "?" + s : "";
}

/**
 * Subscribe to the M11 interim SSE stream using fetch() so the M01 bearer
 * token stays in the Authorization header (never in URL query strings).
 */
function streamTwinFarm(farmId, handlers = {}) {
  const controller = new AbortController();
  let lastEventId = null;
  let closed = false;
  let reconnectTimer = null;

  async function connect() {
    if (closed) return;
    const t = token();
    if (!t) {
      if (handlers.onStatus) handlers.onStatus("disconnected", "Not authenticated");
      return;
    }
    const headers = { Accept: "text/event-stream", Authorization: "Bearer " + t };
    if (lastEventId !== null) headers["Last-Event-ID"] = String(lastEventId);

    if (handlers.onStatus) handlers.onStatus("connecting", "Connecting to interim SSE stream…");
    try {
      const res = await fetch(`${API_BASE}/digital-twin/farms/${encodeURIComponent(farmId)}/stream`, {
        method: "GET",
        headers,
        signal: controller.signal,
      });
      if (res.status === 401) {
        clearToken();
        if (handlers.onStatus) handlers.onStatus("disconnected", "Unauthorized");
        if (handlers.onAuthError) handlers.onAuthError();
        return;
      }
      if (res.status === 403 || res.status === 404) {
        // Not authorized for this farm: retrying cannot help.
        closed = true;
        if (handlers.onStatus) handlers.onStatus("fault", "Farm not accessible");
        if (handlers.onFatal) handlers.onFatal("Farm not accessible (HTTP " + res.status + ")");
        return;
      }
      if (!res.ok || !res.body) {
        throw new Error("SSE stream failed: HTTP " + res.status);
      }
      if (handlers.onStatus) handlers.onStatus("connected", "Live (interim SSE — M12 MQTT pending)");
      if (handlers.onConnected) handlers.onConnected();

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
          let eventId = null;
          const dataLines = [];
          for (const line of block.split("\n")) {
            if (line.startsWith("event:")) eventType = line.slice(6).trim();
            else if (line.startsWith("id:")) eventId = line.slice(3).trim();
            else if (line.startsWith("data:")) dataLines.push(line.slice(5).trim());
          }
          if (!dataLines.length) continue;
          const raw = dataLines.join("\n");
          let parsed = null;
          try { parsed = JSON.parse(raw); } catch (_e) { continue; }
          if (eventId !== null && /^\d+$/.test(eventId)) {
            const numId = parseInt(eventId, 10);
            if (eventType !== "snapshot" && lastEventId !== null && numId <= lastEventId) {
              continue; // Drop duplicate / out-of-order events.
            }
            lastEventId = numId;
          }
          if (eventType === "snapshot" && handlers.onSnapshot) {
            handlers.onSnapshot(parsed);
          } else if (eventType === "sync" && handlers.onSync) {
            handlers.onSync(parsed);
          } else if (handlers.onEvent) {
            handlers.onEvent(eventType, parsed);
          }
        }
      }
    } catch (err) {
      if (closed || err.name === "AbortError") return;
      if (handlers.onStatus) handlers.onStatus("reconnecting", "Stream interrupted; reconnecting…");
    }

    if (!closed) {
      reconnectTimer = setTimeout(connect, 3000);
    }
  }

  connect();

  return {
    close() {
      closed = true;
      if (reconnectTimer) { clearTimeout(reconnectTimer); reconnectTimer = null; }
      controller.abort();
      if (handlers.onStatus) handlers.onStatus("disconnected", "Disconnected");
    },
  };
}

/**
 * Subscribe to the M07 interim location SSE stream using fetch() so the M01
 * bearer token stays in the Authorization header.
 */
function streamFarmLocations(handlers = {}) {
  const controller = new AbortController();
  let lastEventId = null;
  let closed = false;
  let reconnectTimer = null;

  async function connect() {
    if (closed) return;
    const t = token();
    if (!t) {
      if (handlers.onStatus) handlers.onStatus("disconnected", "Not authenticated");
      return;
    }
    const headers = { Accept: "text/event-stream", Authorization: "Bearer " + t };
    if (lastEventId !== null) headers["Last-Event-ID"] = String(lastEventId);
    if (handlers.onStatus) handlers.onStatus("connecting", "Connecting to interim SSE stream…");
    try {
      const res = await fetch(`${API_BASE}/farms/location/stream`, {
        method: "GET",
        headers,
        signal: controller.signal,
      });
      if (res.status === 401) {
        clearToken();
        if (handlers.onStatus) handlers.onStatus("disconnected", "Unauthorized");
        if (handlers.onAuthError) handlers.onAuthError();
        return;
      }
      if (res.status === 403) {
        closed = true;
        if (handlers.onStatus) handlers.onStatus("fault", "Farm map access denied");
        if (handlers.onFatal) handlers.onFatal("Farm map access denied (HTTP 403)");
        return;
      }
      if (!res.ok || !res.body) {
        throw new Error("Location SSE stream failed: HTTP " + res.status);
      }
      if (handlers.onStatus) handlers.onStatus("connected", "Live (interim SSE — M12 MQTT pending)");
      if (handlers.onConnected) handlers.onConnected();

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
          let eventId = null;
          const dataLines = [];
          for (const line of block.split("\n")) {
            if (line.startsWith("event:")) eventType = line.slice(6).trim();
            else if (line.startsWith("id:")) eventId = line.slice(3).trim();
            else if (line.startsWith("data:")) dataLines.push(line.slice(5).trim());
          }
          if (!dataLines.length) continue;
          let parsed = null;
          try { parsed = JSON.parse(dataLines.join("\n")); } catch (_e) { continue; }
          const numId = eventId !== null && /^\d+$/.test(eventId) ? parseInt(eventId, 10) : null;
          if (eventType === "snapshot") {
            if (numId !== null) lastEventId = numId;
            if (handlers.onSnapshot) handlers.onSnapshot(parsed);
            continue;
          }
          if (numId !== null) {
            if (lastEventId !== null && numId <= lastEventId) continue;
            lastEventId = numId;
          }
          if (handlers.onEvent) handlers.onEvent(eventType, parsed);
        }
      }
    } catch (err) {
      if (closed || err.name === "AbortError") return;
      if (handlers.onStatus) handlers.onStatus("reconnecting", "Stream interrupted; reconnecting…");
    }
    if (!closed) reconnectTimer = setTimeout(connect, 3000);
  }

  connect();
  return {
    close() {
      closed = true;
      if (reconnectTimer) { clearTimeout(reconnectTimer); reconnectTimer = null; }
      controller.abort();
      if (handlers.onStatus) handlers.onStatus("disconnected", "Disconnected");
    },
  };
}

const api = {
  login: (u, p) => request("/auth/login", { method: "POST", body: JSON.stringify({ username: u, password: p }) }),
  summary: () => request("/dashboard/summary"),
  farmOverview: () => request("/dashboard/farm-overview"),
  robotOverview: () => request("/dashboard/robot-overview?limit=50"),
  deviceOverview: () => request("/dashboard/device-overview?limit=50"),
  envOverview: () => request("/dashboard/environment-overview"),
  soilOverview: () => request("/dashboard/soil-overview"),
  irrigationOverview: () => request("/dashboard/irrigation-overview"),
  waterOverview: () => request("/dashboard/water-overview"),
  powerOverview: () => request("/dashboard/power-overview"),
  locationOverview: () => request("/dashboard/location-overview"),

  // M07 GPS Tracking and Farm Mapping
  farmMap: () => request("/farms/map"),
  farmBoundary: () => request("/farms/boundary"),
  farmBoundaryRevisions: () => request("/farms/boundary/revisions"),
  farmZones: () => request("/farms/zones"),
  farmPositions: () => request("/farms/positions"),
  robotLocations: (robotUid, params) =>
    request(`/robots/${encodeURIComponent(robotUid)}/locations${_buildQuery(params)}`),
  streamFarmLocations,
  alertsOverview: () => request("/dashboard/alerts-overview"),
  recentActivities: () => request("/dashboard/recent-activities?limit=10"),
  envLatest: () => request("/environment/latest"),

  // M11 Real-Time Digital Twin
  twinFarms: () => request("/digital-twin/farms"),
  twinFarmMeta: (farmId) => request(`/digital-twin/farms/${encodeURIComponent(farmId)}`),
  twinFarmState: (farmId) => request(`/digital-twin/farms/${encodeURIComponent(farmId)}/state`),
  twinRobot: (robotUid) => request(`/digital-twin/robots/${encodeURIComponent(robotUid)}`),
  twinFarmSensors: (farmId, params) =>
    request(`/digital-twin/farms/${encodeURIComponent(farmId)}/sensors${_buildQuery(params)}`),
  twinFarmHistory: (farmId, params) =>
    request(`/digital-twin/farms/${encodeURIComponent(farmId)}/history${_buildQuery(params)}`),
  streamTwinFarm,

  // M08 Irrigation
  irrigationEvents: (deviceId, limit = 50) => request(`/irrigation/devices/${encodeURIComponent(deviceId)}/events?limit=${limit}`),
  createIrrigationEvent: (deviceId, body) => request(`/irrigation/devices/${encodeURIComponent(deviceId)}/events`, { method: "POST", body: JSON.stringify(body) }),
  irrigationSchedules: (deviceId) => request(`/irrigation/devices/${encodeURIComponent(deviceId)}/schedules`),
  createIrrigationSchedule: (deviceId, body) => request(`/irrigation/devices/${encodeURIComponent(deviceId)}/schedules`, { method: "POST", body: JSON.stringify(body) }),
  irrigationSettings: (deviceId) => request(`/irrigation/devices/${encodeURIComponent(deviceId)}/settings`),
  updateIrrigationSettings: (deviceId, body) => request(`/irrigation/devices/${encodeURIComponent(deviceId)}/settings`, { method: "PUT", body: JSON.stringify(body) }),

  // M09 Water
  waterLatest: (deviceId) => request(`/water/devices/${encodeURIComponent(deviceId)}/latest`),
  ingestTankReading: (deviceId, body) => request(`/water/devices/${encodeURIComponent(deviceId)}/tank-readings`, { method: "POST", body: JSON.stringify(body) }),
  ingestFlowReading: (deviceId, body) => request(`/water/devices/${encodeURIComponent(deviceId)}/flow-readings`, { method: "POST", body: JSON.stringify(body) }),
  updateWaterThresholds: (deviceId, body) => request(`/water/devices/${encodeURIComponent(deviceId)}/thresholds`, { method: "PUT", body: JSON.stringify(body) }),

  // M10 Power
  powerLatest: (deviceId) => request(`/power/devices/${encodeURIComponent(deviceId)}/latest`),
  ingestPowerReading: (deviceId, body) => request(`/power/devices/${encodeURIComponent(deviceId)}/readings`, { method: "POST", body: JSON.stringify(body) }),
  updatePowerThresholds: (deviceId, body) => request(`/power/devices/${encodeURIComponent(deviceId)}/thresholds`, { method: "PUT", body: JSON.stringify(body) }),

  // M12 IoT
  iotMessages: (limit = 50) => request(`/iot/messages?limit=${limit}`),
  iotBroker: () => request("/iot/broker"),

  // M13 Alerts
  alerts: (limit = 50) => request(`/alerts?limit=${limit}`),
  createAlert: (body) => request("/alerts", { method: "POST", body: JSON.stringify(body) }),
  updateAlert: (alertId, status) => request(`/alerts/${encodeURIComponent(alertId)}`, { method: "PATCH", body: JSON.stringify({ status }) }),
  alertRules: () => request("/alerts/rules"),
  createAlertRule: (body) => request("/alerts/rules", { method: "POST", body: JSON.stringify(body) }),
  updateAlertRule: (ruleId, body) => request(`/alerts/rules/${encodeURIComponent(ruleId)}`, { method: "PATCH", body: JSON.stringify(body) }),
  deleteAlertRule: (ruleId) => request(`/alerts/rules/${encodeURIComponent(ruleId)}`, { method: "DELETE" }),
  notifications: () => request("/notifications"),
  markNotificationRead: (notificationId) => request(`/notifications/${encodeURIComponent(notificationId)}/read`, { method: "PATCH" }),

  // M17 Safety
  faults: () => request("/safety/faults"),
  createFault: (body) => request("/safety/faults", { method: "POST", body: JSON.stringify(body) }),
  resolveFault: (faultId, resolutionNote) => request(`/safety/faults/${encodeURIComponent(faultId)}/resolve`, { method: "POST", body: JSON.stringify({ resolution_note: resolutionNote }) }),

  // M14 Analytics
  analyticsAggregates: (metricGroup) => request(`/analytics/aggregates${_buildQuery({ metric_group: metricGroup })}`),
  rebuildAnalytics: () => request("/analytics/aggregates/rebuild", { method: "POST" }),
  retentionPolicies: () => request("/analytics/retention"),
  updateRetentionPolicy: (tableName, body) => request(`/analytics/retention/${encodeURIComponent(tableName)}`, { method: "PUT", body: JSON.stringify(body) }),

  // M15 Reports
  createReport: (body) => request("/reports", { method: "POST", body: JSON.stringify(body) }),
  reports: () => request("/reports"),
  downloadReportUrl: (reportUid) => API_BASE + `/reports/${encodeURIComponent(reportUid)}/download`,
  downloadReport: async (reportUid) => {
    const t = token();
    const res = await fetch(API_BASE + `/reports/${encodeURIComponent(reportUid)}/download`, {
      headers: t ? { Authorization: "Bearer " + t } : {},
    });
    if (!res.ok) throw new Error(await res.text());
    return res.blob();
  },

  // M16 Settings
  systemSettings: () => request("/settings/system"),
  updateSystemSetting: (key, body) => request(`/settings/system/${encodeURIComponent(key)}`, { method: "PUT", body: JSON.stringify(body) }),
  userSettings: () => request("/settings/user"),
  updateUserSetting: (key, body) => request(`/settings/user/${encodeURIComponent(key)}`, { method: "PUT", body: JSON.stringify(body) }),

  // M18 Integration
  integrationStatus: () => request("/integration/status"),
  integrationSelfTest: () => request("/integration/self-test", { method: "POST" }),

  // M19-M22 AI
  aiModels: () => request("/ai/models"),
  registerAiModel: (body) => request("/ai/models", { method: "POST", body: JSON.stringify(body) }),
  aiInferences: () => request("/ai/inferences"),
  createAiInference: (body) => request("/ai/inferences", { method: "POST", body: JSON.stringify(body) }),
  aiAdvisories: () => request("/ai/advisories"),
  createAiAdvisory: (body) => request("/ai/advisories", { method: "POST", body: JSON.stringify(body) }),
};

window.FarmTwinAPI = { api, token, setToken, clearToken };
