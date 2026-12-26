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
  dashboardView.classList.add("hidden");
  loginView.classList.remove("hidden");
}
window.FarmTwinShowLogin = showLogin;

function switchNav(tab) {
  document.querySelectorAll("[data-nav]").forEach((a) => {
    a.classList.toggle("active", a.dataset.nav === tab);
  });
  const dashSec = el("dashboardSection");
  const twinSec = el("twinSection");
  if (tab === "twin") {
    stopPolling();
    if (dashSec) dashSec.classList.add("hidden");
    if (twinSec) twinSec.classList.remove("hidden");
    if (window.FarmTwinApp) window.FarmTwinApp.open();
  } else {
    if (window.FarmTwinApp) window.FarmTwinApp.close();
    if (twinSec) twinSec.classList.add("hidden");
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
      const sources = (s.data_sources || []).map(d => `<li><span class="dot ${d.status === 'available' ? 'green' : 'orange'}"></span> ${d.module}: ${d.status}</li>`).join("");
      farmOl.innerHTML = sources || "<li>No data sources</li>";
    } else {
      farmOl.innerHTML = "<li class='error-text'>Failed to load summary</li>";
    }

    // Sensor data from environment overview
    const sensorList = el("sensorList");
    if (envOverview.status === "fulfilled") {
      const env = envOverview.value;
      const readings = env.latest_readings || [];
      if (readings.length === 0) {
        sensorList.innerHTML = "<li>No environmental readings</li>";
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
        sensorList.innerHTML = items.map(([ico, name, val]) =>
          `<li><span class="ico">${ico}</span> ${name} <span class="val">${val}</span></li>`).join("");
        // freshness line
        const fresh = readings.map(r => freshnessLabel(r)).join(", ");
        sensorList.innerHTML += `<li class="muted small">Freshness: ${fresh}</li>`;
      }
    } else {
      sensorList.innerHTML = "<li class='error-text'>Failed to load environment data</li>";
    }

    // Device status list
    const deviceList = el("deviceList");
    if (deviceOverview.status === "fulfilled") {
      const devs = deviceOverview.value.items || [];
      if (devs.length === 0) {
        deviceList.innerHTML = "<li>No devices registered</li>";
      } else {
        deviceList.innerHTML = devs.map(d =>
          `<li><span class="dot ${d.online ? 'green' : 'orange'}"></span> ${d.device_id} <span class="val">${d.status} ${d.online ? 'online' : 'offline'}</span></li>`
        ).join("");
      }
    } else {
      deviceList.innerHTML = "<li class='error-text'>Failed to load devices</li>";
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
        robotBox.innerHTML = `Name: ${r.name || r.robot_uid}<br>Status: ${r.status} / ${r.operational_status}<br>Online: ${r.online ? 'yes' : 'no'}`;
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
        irrBox.textContent = "M08/M09 not implemented. No irrigation data available.";
        irrBadge.textContent = "Not integrated";
        irrBadge.className = "badge grey";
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
        alertsBox.innerHTML = a.items.map(x => `<div>${x.description || x.message}</div>`).join("");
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
