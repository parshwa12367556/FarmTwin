// FarmTwin API client. Uses M01 bearer token auth.
const API_BASE = window.FARMTWIN_API_BASE || "http://127.0.0.1:8000/api/v1";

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
};

window.FarmTwinAPI = { api, token, setToken, clearToken };
