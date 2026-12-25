// FarmTwin API client. Uses M01 bearer token auth.
const API_BASE = (window.FARMTWIN_API_BASE || "http://127.0.0.1:8000/api/v1");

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
    try { body = await res.text(); } catch (e) {}
    throw new Error(res.status + " " + body);
  }
  return res.json();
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
};

window.FarmTwinAPI = { api, token, setToken, clearToken };
