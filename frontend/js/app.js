const { api, token, setToken, clearToken } = window.FarmTwinAPI;

const loginView = document.getElementById("loginView");
const dashboardView = document.getElementById("dashboardView");
const loginForm = document.getElementById("loginForm");
const loginError = document.getElementById("loginError");
const statusBar = document.getElementById("statusBar");

function showDashboard() {
  loginView.classList.add("hidden");
  dashboardView.classList.remove("hidden");
}
function showLogin() {
  if (window.FarmTwinApp) window.FarmTwinApp.close();
  if (window.FarmMapApp) window.FarmMapApp.close();
  if (window.FarmOperationsApp) window.FarmOperationsApp.close();
  dashboardView.classList.add("hidden");
  loginView.classList.remove("hidden");
}
window.FarmTwinShowLogin = showLogin;

function switchNav(tab) {
  document.querySelectorAll("[data-nav]").forEach((a) => {
    a.classList.toggle("active", a.dataset.nav === tab);
  });
  const dashSec = el("dashboardSection");
  const mapSec = el("mapSection");
  const operationsSec = el("operationsSection");
  const twinSec = el("twinSection");
  if (tab === "twin") {
    stopPolling();
    if (window.FarmMapApp) window.FarmMapApp.close();
    if (window.FarmOperationsApp) window.FarmOperationsApp.close();
    if (dashSec) dashSec.classList.add("hidden");
    if (mapSec) mapSec.classList.add("hidden");
    if (operationsSec) operationsSec.classList.add("hidden");
    if (twinSec) twinSec.classList.remove("hidden");
    if (window.FarmTwinApp) window.FarmTwinApp.open();
  } else if (tab === "map") {
    stopPolling();
    if (window.FarmTwinApp) window.FarmTwinApp.close();
    if (window.FarmOperationsApp) window.FarmOperationsApp.close();
    if (dashSec) dashSec.classList.add("hidden");
    if (twinSec) twinSec.classList.add("hidden");
    if (operationsSec) operationsSec.classList.add("hidden");
    if (mapSec) mapSec.classList.remove("hidden");
    if (window.FarmMapApp) window.FarmMapApp.open();
  } else if (tab === "operations") {
    stopPolling();
    if (window.FarmTwinApp) window.FarmTwinApp.close();
    if (window.FarmMapApp) window.FarmMapApp.close();
    if (dashSec) dashSec.classList.remove("hidden");
    const dashLayout = dashSec?.querySelector(".layout");
    dashLayout?.classList.add("operations-active");
    const bottomRow = dashSec?.querySelector(".bottom-row");
    if (bottomRow) bottomRow.classList.add("hidden");
    if (mapSec) mapSec.classList.add("hidden");
    if (twinSec) twinSec.classList.add("hidden");
    if (operationsSec) operationsSec.classList.remove("hidden");
    if (window.FarmOperationsApp) window.FarmOperationsApp.open();
  } else {
    if (window.FarmTwinApp) window.FarmTwinApp.close();
    if (window.FarmMapApp) window.FarmMapApp.close();
    if (window.FarmOperationsApp) window.FarmOperationsApp.close();
    const dashLayout = dashSec?.querySelector(".layout");
    dashLayout?.classList.remove("operations-active");
    const bottomRow = dashSec?.querySelector(".bottom-row");
    if (bottomRow) bottomRow.classList.remove("hidden");
    if (twinSec) twinSec.classList.add("hidden");
    if (mapSec) mapSec.classList.add("hidden");
    if (operationsSec) operationsSec.classList.add("hidden");
    if (dashSec) dashSec.classList.remove("hidden");
    refreshAll();
    startPolling();
  }
}

document.querySelectorAll("[data-nav]").forEach((link) => {
  link.addEventListener("click", (e) => {
    e.preventDefault();
    switchNav(link.dataset.nav);
  });
});

const openTwinQuickBtn = document.getElementById("openTwinQuickBtn");
if (openTwinQuickBtn) {
  openTwinQuickBtn.addEventListener("click", () => switchNav("twin"));
}
const openOperationsQuickBtn = document.getElementById("openOperationsQuickBtn");
if (openOperationsQuickBtn) {
  openOperationsQuickBtn.addEventListener("click", () => {
    switchNav("operations");
    document.querySelector('[data-module-tab="irrigation"]')?.click();
  });
}
const openMapQuickBtn = document.getElementById("openMapQuickBtn");
if (openMapQuickBtn) {
  openMapQuickBtn.addEventListener("click", () => switchNav("map"));
}
const openAlertsQuickBtn = document.getElementById("openAlertsQuickBtn");
if (openAlertsQuickBtn) {
  openAlertsQuickBtn.addEventListener("click", () => {
    switchNav("operations");
    document.querySelector('[data-module-tab="alerts"]')?.click();
  });
}

async function doLogin(u, p) {
  loginError.textContent = "";
  try {
    const res = await api.login(u, p);
    setToken(res.access_token);
    showDashboard();
    await refreshAll();
    startPolling();
  } catch (e) {
    loginError.textContent = "Login failed: " + e.message;
  }
}

loginForm.addEventListener("submit", (e) => {
  e.preventDefault();
  doLogin(document.getElementById("username").value, document.getElementById("password").value);
});

document.getElementById("logoutBtn").addEventListener("click", () => {
  clearToken();
  stopPolling();
  showLogin();
});

// ---- rendering helpers ----
function el(id) { return document.getElementById(id); }
function fmt(v) { return (v === null || v === undefined) ? "—" : v; }
function replaceList(container, items) {
  container.replaceChildren();
  items.forEach((item) => container.appendChild(item));
}
function makeLi(text, className = "") {
  const li = document.createElement("li");
  li.textContent = text;
  if (className) li.className = className;
  return li;
}
function freshnessLabel(item) {
  if (!item) return "no data";
  if (item.freshness_status) return item.freshness_status;
  return item.stale ? "stale" : "fresh";
}

async function refreshAll() {
  try {
    const [summary, envOverview, robotOverview, deviceOverview, irrigation, alerts] = await Promise.allSettled([
      api.summary(),
      api.envOverview(),
      api.robotOverview(),
      api.deviceOverview(),
      api.irrigationOverview(),
      api.alertsOverview(),
    ]);

    // Farm overview from summary data_sources
    const farmOl = el("farmOverview");
    if (summary.status === "fulfilled") {
      const s = summary.value;
      const sources = s.data_sources || [];
      if (sources.length === 0) {
        replaceList(farmOl, [makeLi("No data sources")]);
      } else {
        replaceList(farmOl, sources.map((d) => {
          const li = document.createElement("li");
          const dot = document.createElement("span");
          dot.className = "dot " + (d.status === "available" ? "green" : "orange");
          li.appendChild(dot);
          li.append(" " + fmt(d.module) + ": " + fmt(d.status));
          return li;
        }));
      }
    } else {
      replaceList(farmOl, [makeLi("Failed to load summary", "error-text")]);
    }

    // Sensor data from environment overview
    const sensorList = el("sensorList");
    if (envOverview.status === "fulfilled") {
      const env = envOverview.value;
      const readings = env.latest_readings || [];
      if (readings.length === 0) {
        replaceList(sensorList, [makeLi("No environmental readings")]);
      } else {
        // average across devices
        const avg = (key) => {
          const vals = readings.map(r => r[key]).filter(v => v !== null && v !== undefined);
          if (!vals.length) return null;
          return vals.reduce((a,b)=>a+b,0)/vals.length;
        };
        const temp = avg("temperature_c");
        const hum = avg("humidity_percent");
        const sm = avg("soil_moisture_percent") !== null ? avg("soil_moisture_percent") : null;
        // environment schema has no soil_moisture; use available fields
        const items = [
          ["🌡️", "Temperature", temp !== null ? temp.toFixed(1) + " °C" : "—"],
          ["💧", "Humidity", hum !== null ? Math.round(hum) + " %" : "—"],
          ["🧪", "Soil pH", "—"],
          ["🍃", "Soil EC", "—"],
        ];
        // Add rain status from first reading
        const rain = readings[0].rain_status;
        items.push(["🌧️", "Rain", rain || "—"]);
        replaceList(sensorList, items.map(([ico, name, val]) => {
          const li = document.createElement("li");
          const icon = document.createElement("span");
          icon.className = "ico";
          icon.textContent = ico;
          const value = document.createElement("span");
          value.className = "val";
          value.textContent = val;
          li.appendChild(icon);
          li.append(" " + name + " ");
          li.appendChild(value);
          return li;
        }));
        // freshness line
        const fresh = readings.map(r => freshnessLabel(r)).join(", ");
        sensorList.appendChild(makeLi("Freshness: " + fresh, "muted small"));
      }
    } else {
      replaceList(sensorList, [makeLi("Failed to load environment data", "error-text")]);
    }

    // Device status list
    const deviceList = el("deviceList");
    if (deviceOverview.status === "fulfilled") {
      const devs = deviceOverview.value.items || [];
      if (devs.length === 0) {
        replaceList(deviceList, [makeLi("No devices registered")]);
      } else {
        replaceList(deviceList, devs.map((d) => {
          const li = document.createElement("li");
          const dot = document.createElement("span");
          dot.className = "dot " + (d.online ? "green" : "orange");
          const value = document.createElement("span");
          value.className = "val";
          value.textContent = fmt(d.status) + " " + (d.online ? "online" : "offline");
          li.appendChild(dot);
          li.append(" " + fmt(d.device_id) + " ");
          li.appendChild(value);
          return li;
        }));
      }
    } else {
      replaceList(deviceList, [makeLi("Failed to load devices", "error-text")]);
    }

    // Robot status
    const robotBox = el("robotBox");
    const robotBadge = el("robotBadge");
    if (robotOverview.status === "fulfilled") {
      const robots = robotOverview.value.items || [];
      if (robots.length === 0) {
        robotBox.textContent = "No robots registered.";
        robotBadge.textContent = "—";
        robotBadge.className = "badge grey";
      } else {
        const r = robots[0];
        robotBox.textContent =
          "Name: " + fmt(r.name || r.robot_uid) +
          "\nStatus: " + fmt(r.status) + " / " + fmt(r.operational_status) +
          "\nOnline: " + (r.online ? "yes" : "no");
        robotBadge.textContent = r.online ? "Online" : "Offline";
        robotBadge.className = r.online ? "badge green" : "badge grey";
      }
    } else {
      robotBox.textContent = "Failed to load robots.";
      robotBadge.textContent = "Error";
    }

    // Irrigation
    const irrBox = el("irrBox");
    const irrBadge = el("irrBadge");
    if (irrigation.status === "fulfilled") {
      const i = irrigation.value;
      const status = i.irrigation_system_status;
      if (status === null || status === undefined) {
        irrBox.textContent = "M08 Irrigation and M09 Water APIs are available in Operations.";
        irrBadge.textContent = "Available";
        irrBadge.className = "badge green";
      } else {
        irrBox.textContent = "Status: " + status;
        irrBadge.textContent = "Available";
        irrBadge.className = "badge green";
      }
    } else {
      irrBox.textContent = "Failed to load irrigation data.";
    }

    // Alerts
    const alertsBox = el("alertsBox");
    if (alerts.status === "fulfilled") {
      const a = alerts.value;
      if (!a.items || a.items.length === 0) {
        alertsBox.textContent = "No alerts (M13 not implemented).";
      } else {
        alertsBox.replaceChildren();
        a.items.forEach((x) => {
          const div = document.createElement("div");
          div.textContent = fmt(x.description || x.message);
          alertsBox.appendChild(div);
        });
      }
    } else {
      alertsBox.textContent = "Failed to load alerts.";
    }

    // Location
    const locBox = el("locationBox");
    try {
      const loc = await api.locationOverview();
      if (loc.location_available) {
        const latest = loc.latest_robot_location;
        if (latest && latest.latitude !== null && latest.longitude !== null) {
          locBox.textContent = `Latest Robot GPS (M07, ${loc.freshness || "unknown"}): ${latest.latitude.toFixed(6)}, ${latest.longitude.toFixed(6)}`;
        } else {
          locBox.textContent = `Farm boundary registered (${loc.zone_count || 0} zones, ${loc.sensor_count || 0} sensors). No robot GPS fix yet.`;
        }
      } else {
        locBox.textContent = "No farm boundary or robot GPS recorded yet (M07 available).";
      }
    } catch (e) {
      locBox.textContent = "Failed to load location overview.";
    }

    statusBar.textContent = "Last update: " + new Date().toLocaleTimeString();
  } catch (e) {
    statusBar.textContent = "Update failed: " + e.message;
    if (e.message === "unauthorized") showLogin();
  }
}

let pollHandle = null;
function startPolling() {
  stopPolling();
  pollHandle = setInterval(refreshAll, 10000);
}
function stopPolling() {
  if (pollHandle) { clearInterval(pollHandle); pollHandle = null; }
}

// Auto-login if token exists
if (token()) {
  showDashboard();
  refreshAll().then(startPolling).catch(() => showLogin());
} else {
  showLogin();
}
