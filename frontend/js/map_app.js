/**
 * FarmTwin M07 — GPS Tracking and Farm Map controller.
 *
 * Uses only M07 farm boundary, zone, robot GPS history, sensor position and
 * interim SSE location APIs. Reuses the shared FarmGeoMap SVG renderer.
 */
(function () {
  const { api } = window.FarmTwinAPI;

  let mapView = null;
  let activeStream = null;
  let currentData = null; // adapted state for FarmGeoMap
  let currentHistory = [];
  let unpositionedDevices = [];
  let selectedItem = null;
  let layers = { zones: true, sensors: true, robots: true, history: true };
  let lastRenderSignature = null;
  let refreshTimer = null;
  let hasConnectedOnce = false;
  let active = false;

  function el(id) { return document.getElementById(id); }

  function esc(val) {
    return String(val ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function fmtTime(iso) {
    if (!iso) return "—";
    const d = new Date(iso);
    return Number.isNaN(d.getTime()) ? String(iso) : d.toLocaleString();
  }

  function badgeClass(status) {
    if (status === "online" || status === "fresh" || status === "verified" || status === "connected" || status === "active") return "badge green";
    if (status === "stale" || status === "draft" || status === "connecting" || status === "reconnecting") return "badge amber";
    if (status === "fault" || status === "invalid" || status === "error") return "badge red";
    return "badge grey";
  }

  function setBadge(state, label) {
    const b = el("mapStreamBadge");
    if (!b) return;
    b.className = badgeClass(state);
    b.textContent = label || state;
  }

  function setNotice(message, isError) {
    const n = el("mapErrorNotice");
    if (!n) return;
    if (!message) {
      n.classList.add("hidden");
      n.textContent = "";
      return;
    }
    n.textContent = message;
    n.classList.remove("hidden");
    n.style.borderColor = isError ? "rgba(248,81,73,0.6)" : "rgba(240,136,62,0.45)";
    n.style.color = isError ? "#f85149" : "#f0883e";
  }

  function adaptMapData(mapData) {
    const fb = mapData.farm_boundary;
    const farm = fb ? {
      farm_boundary_id: fb.farm_boundary_id,
      farm_name: fb.farm_name,
      utara_number: fb.utara_number,
      boundary: fb.boundary,
      area_sqm: fb.area_sqm,
      area_acres: fb.area_acres,
      status: fb.status,
      revision: fb.revision,
      verified_at: fb.verified_at,
      updated_at: fb.updated_at,
    } : null;
    const zones = (mapData.zones || []).map((z) => Object.assign({}, z, {
      sensor_ids: (mapData.sensor_positions || [])
        .filter((s) => s.farm_zone_id === z.zone_id)
        .map((s) => s.device_id),
    }));
    const zoneNameById = {};
    zones.forEach((z) => { zoneNameById[z.zone_id] = z.name; });
    const sensors = (mapData.sensor_positions || []).map((s) => Object.assign({}, s, {
      position_available: true,
      device_name: s.device_id,
      freshness: s.status,
      connection_status: s.status,
      farm_zone_name: s.farm_zone_id ? zoneNameById[s.farm_zone_id] : null,
    }));
    const robots = (mapData.robots || []).map((r) => {
      const loc = r.latest_location;
      return {
        robot_uid: r.robot_uid,
        name: r.name || r.robot_uid,
        online: r.online,
        connection_status: r.location_status,
        location_status: r.location_status,
        movement_state: r.location_status,
        device_id: loc ? loc.device_id : null,
        gps: loc ? {
          location_available: true,
          latitude: loc.latitude,
          longitude: loc.longitude,
          accuracy_meters: loc.accuracy_meters,
          fix_quality: loc.fix_quality,
          freshness: loc.freshness,
          received_at: loc.received_at,
          device_timestamp: loc.device_timestamp,
          age_seconds: loc.age_seconds,
          location_status: loc.location_status,
        } : {
          location_available: false,
          freshness: "no_data",
          location_status: r.location_status,
        },
      };
    });
    return {
      farm_boundary_id: fb ? fb.farm_boundary_id : null,
      farm,
      zones,
      sensors,
      robots,
      generated_at: mapData.generated_at,
    };
  }

  function stateSignature(state) {
    if (!state) return "null";
    return JSON.stringify({
      f: state.farm
        ? [state.farm.farm_boundary_id, state.farm.farm_name, state.farm.revision, state.farm.status, state.farm.updated_at, state.farm.area_sqm]
        : null,
      z: (state.zones || []).map((z) => [z.zone_id, z.name, z.status, z.area_sqm]),
      s: (state.sensors || []).map((s) => [s.device_id, s.latitude, s.longitude, s.status, s.farm_zone_id]),
      r: (state.robots || []).map((r) => [
        r.robot_uid,
        r.connection_status,
        r.gps.location_available,
        r.gps.latitude,
        r.gps.longitude,
        r.gps.freshness,
        r.gps.received_at,
      ]),
    });
  }

  function renderKpis() {
    const strip = el("mapKpiStrip");
    if (!strip) return;
    if (!currentData || !currentData.farm) {
      strip.innerHTML = `<div class="twin-kpi"><span class="k-label">Farm</span><strong>No boundary registered</strong><span class="k-sub">M07 farm mapping</span></div>`;
      return;
    }
    const f = currentData.farm;
    const robots = currentData.robots || [];
    const statusCounts = {};
    robots.forEach((r) => { statusCounts[r.connection_status] = (statusCounts[r.connection_status] || 0) + 1; });
    const statusText = Object.entries(statusCounts).map(([k, v]) => `${v} ${k}`).join(" · ") || "0 robots";
    const area = f.area_acres !== null && f.area_acres !== undefined
      ? `${f.area_acres.toFixed(2)} acres (${Math.round(f.area_sqm || 0)} m²)`
      : "—";
    strip.innerHTML = `
      <div class="twin-kpi"><span class="k-label">Farm</span><strong>${esc(f.farm_name)}</strong><span class="k-sub">${esc(f.status)} · rev ${esc(f.revision)}</span></div>
      <div class="twin-kpi"><span class="k-label">Area</span><strong>${esc(area)}</strong><span class="k-sub">${(currentData.zones || []).length} zone(s)</span></div>
      <div class="twin-kpi"><span class="k-label">Robots</span><strong>${robots.length}</strong><span class="k-sub">${esc(statusText)}</span></div>
      <div class="twin-kpi"><span class="k-label">Sensors</span><strong>${(currentData.sensors || []).length} positioned</strong><span class="k-sub">${unpositionedDevices.length} without position</span></div>
      <div class="twin-kpi"><span class="k-label">Last Sync</span><strong>${esc(fmtTime(currentData.generated_at))}</strong><span class="k-sub">M07 interim SSE</span></div>
    `;
  }

  function renderRobotList() {
    const box = el("mapRobotList");
    if (!box) return;
    const robots = (currentData && currentData.robots) || [];
    if (!robots.length) {
      box.innerHTML = `<div class="muted small">No authorized robots registered.</div>`;
      return;
    }
    box.innerHTML = robots.map((r) => `
      <button type="button" class="twin-chip-btn" data-map-robot="${esc(r.robot_uid)}">
        <span>🤖 ${esc(r.name)}</span>
        <span class="${badgeClass(r.connection_status)}">${esc(r.connection_status)}</span>
      </button>
    `).join("");
    box.querySelectorAll("[data-map-robot]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const robot = robots.find((r) => r.robot_uid === btn.dataset.mapRobot);
        if (robot) selectOnMap({ kind: "robot", id: robot.robot_uid, data: robot });
      });
    });
  }

  function renderSensorList() {
    const box = el("mapSensorList");
    if (!box) return;
    const sensors = (currentData && currentData.sensors) || [];
    const parts = [];
    if (sensors.length) {
      parts.push(sensors.map((s) => `
        <button type="button" class="twin-chip-btn" data-map-sensor="${esc(s.device_id)}">
          <span>📡 ${esc(s.device_name)}</span>
          <span class="${badgeClass(s.status)}">${esc(s.status)}</span>
        </button>
      `).join(""));
    } else {
      parts.push(`<div class="muted small">No sensor position is registered in M07.</div>`);
    }
    if (unpositionedDevices.length) {
      parts.push(`<div class="muted small" style="margin-top:8px;">Position unavailable (not placed on map):</div>`);
      parts.push(unpositionedDevices.map((d) => `
        <button type="button" class="twin-chip-btn" data-map-unpositioned="${esc(d.device_id)}">
          <span>${esc(d.name || d.device_id)}</span>
          <span class="badge grey">no position</span>
        </button>
      `).join(""));
    }
    box.innerHTML = parts.join("");
    box.querySelectorAll("[data-map-sensor]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const sensor = sensors.find((s) => s.device_id === btn.dataset.mapSensor);
        if (sensor) selectOnMap({ kind: "sensor", id: sensor.device_id, data: sensor });
      });
    });
    box.querySelectorAll("[data-map-unpositioned]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const dev = unpositionedDevices.find((d) => d.device_id === btn.dataset.mapUnpositioned);
        if (dev) selectOnMap({ kind: "sensor_unpositioned", id: dev.device_id, data: dev });
      });
    });
  }

  function renderInspector() {
    const panel = el("mapInspectorBody");
    if (!panel) return;
    if (!selectedItem) {
      panel.innerHTML = `<div class="muted small">Click a farm boundary, zone, robot marker or sensor marker to inspect real M07 data.</div>`;
      return;
    }
    if (selectedItem.kind === "farm") {
      const f = selectedItem.data;
      panel.innerHTML = `
        <h3>Farm: ${esc(f.farm_name)}</h3>
        <div class="insp-grid">
          <div><span>Status</span><span class="${badgeClass(f.status)}">${esc(f.status)}</span></div>
          <div><span>Revision</span><strong>${esc(f.revision)}</strong></div>
          <div><span>Area</span><strong>${f.area_acres ? f.area_acres.toFixed(2) + " acres" : "—"}</strong></div>
          <div><span>Area (m²)</span><strong>${f.area_sqm ? Math.round(f.area_sqm) : "—"}</strong></div>
          <div><span>Utara No.</span><strong>${esc(f.utara_number || "—")}</strong></div>
          <div><span>Verified</span><strong>${esc(fmtTime(f.verified_at))}</strong></div>
          <div><span>Updated</span><strong>${esc(fmtTime(f.updated_at))}</strong></div>
        </div>
        <div class="muted small">Source: M07 Farm Boundary</div>
      `;
      return;
    }
    if (selectedItem.kind === "zone") {
      const z = selectedItem.data;
      panel.innerHTML = `
        <h3>Zone: ${esc(z.name)}</h3>
        <div class="insp-grid">
          <div><span>Status</span><span class="${badgeClass(z.status)}">${esc(z.status)}</span></div>
          <div><span>Type</span><strong>${esc(z.zone_type || "—")}</strong></div>
          <div><span>Crop</span><strong>${esc(z.crop || "—")}</strong></div>
          <div><span>Area</span><strong>${z.area_acres ? z.area_acres.toFixed(2) + " acres" : "—"}</strong></div>
          <div><span>Sensors</span><strong>${z.sensor_ids && z.sensor_ids.length ? esc(z.sensor_ids.join(", ")) : "None positioned"}</strong></div>
        </div>
        <div class="muted small">Source: M07 Farm Zones</div>
      `;
      return;
    }
    if (selectedItem.kind === "sensor_unpositioned") {
      const d = selectedItem.data;
      panel.innerHTML = `
        <h3>Device: ${esc(d.name || d.device_id)}</h3>
        <div class="insp-grid">
          <div><span>Device ID</span><strong>${esc(d.device_id)}</strong></div>
          <div><span>Position</span><strong>Unavailable (not registered in M07)</strong></div>
          <div><span>Connectivity</span><span class="${badgeClass(d.connectivity_status || "unknown")}">${esc(d.connectivity_status || "unknown")}</span></div>
        </div>
        <div class="muted small">No position is invented. Register a position with PUT /api/v1/devices/{device_id}/position.</div>
      `;
      return;
    }
    if (selectedItem.kind === "sensor") {
      const s = selectedItem.data;
      const pos = s.position_available
        ? `${s.latitude.toFixed(6)}, ${s.longitude.toFixed(6)} (±${s.accuracy_meters ?? "—"} m)`
        : "Unavailable";
      panel.innerHTML = `
        <h3>Sensor: ${esc(s.device_name || s.device_id)}</h3>
        <div class="insp-grid">
          <div><span>Device ID</span><strong>${esc(s.device_id)}</strong></div>
          <div><span>Position</span><strong>${esc(pos)}</strong></div>
          <div><span>Status</span><span class="${badgeClass(s.status)}">${esc(s.status)}</span></div>
          <div><span>Zone</span><strong>${esc(s.farm_zone_name || "Unassigned")}</strong></div>
          <div><span>Verified</span><strong>${esc(fmtTime(s.verified_at))}</strong></div>
          <div><span>Updated</span><strong>${esc(fmtTime(s.updated_at))}</strong></div>
        </div>
        <div class="muted small">Source: M07 Sensor Position (registered coordinates only)</div>
      `;
      return;
    }
    if (selectedItem.kind === "robot") {
      const r = selectedItem.data;
      const g = r.gps || {};
      const posText = g.location_available
        ? `${g.latitude.toFixed(6)}, ${g.longitude.toFixed(6)}`
        : "No GPS fix recorded";
      panel.innerHTML = `
        <h3>Robot: ${esc(r.name || r.robot_uid)}</h3>
        <div class="insp-grid">
          <div><span>Robot UID</span><strong>${esc(r.robot_uid)}</strong></div>
          <div><span>Location State</span><span class="${badgeClass(r.connection_status)}">${esc(r.connection_status)}</span></div>
          <div><span>Robot Online</span><strong>${r.online === null || r.online === undefined ? "unknown" : (r.online ? "yes" : "no")}</strong></div>
          <div><span>Position</span><strong>${esc(posText)}</strong></div>
          <div><span>Accuracy</span><strong>${g.accuracy_meters !== null && g.accuracy_meters !== undefined ? esc(g.accuracy_meters + " m") : "—"}</strong></div>
          <div><span>Fix Quality</span><strong>${esc(g.fix_quality || "—")}</strong></div>
          <div><span>GPS Freshness</span><span class="${badgeClass(g.freshness)}">${esc(g.freshness || "—")}</span></div>
          <div><span>Device Timestamp</span><strong>${esc(fmtTime(g.device_timestamp))}</strong></div>
          <div><span>Received At</span><strong>${esc(fmtTime(g.received_at))}</strong></div>
          <div><span>Age (s)</span><strong>${g.age_seconds !== null && g.age_seconds !== undefined ? esc(g.age_seconds) : "—"}</strong></div>
        </div>
        <div class="muted small">Source: M07 robot GPS telemetry. No browser or estimated position is used.</div>
      `;
    }
  }

  function selectOnMap(selection) {
    selectedItem = selection;
    if (mapView) mapView.setSelected(selection);
    renderInspector();
  }

  function applyData(mapData, options = {}) {
    if (!mapData) return;
    const adapted = adaptMapData(mapData);
    currentData = adapted;
    const sig = stateSignature(adapted);
    if (sig !== lastRenderSignature) {
      lastRenderSignature = sig;
      if (mapView) mapView.setData(adapted, currentHistory);
    }
    renderKpis();
    renderRobotList();
    renderSensorList();
    if (selectedItem) {
      if (selectedItem.kind === "farm" && adapted.farm) selectedItem.data = adapted.farm;
      else if (selectedItem.kind === "zone") {
        const z = adapted.zones.find((x) => x.zone_id === selectedItem.id);
        if (z) selectedItem.data = z;
      } else if (selectedItem.kind === "sensor") {
        const s = adapted.sensors.find((x) => x.device_id === selectedItem.id);
        if (s) selectedItem.data = s;
      } else if (selectedItem.kind === "robot") {
        const r = adapted.robots.find((x) => x.robot_uid === selectedItem.id);
        if (r) selectedItem.data = r;
      }
      renderInspector();
    }
    if (options.history !== undefined) {
      currentHistory = options.history;
      if (mapView && currentData) mapView.setData(currentData, currentHistory);
    }
  }

  async function loadUnpositioned() {
    try {
      const res = await api.deviceOverview();
      const items = res.items || [];
      const positioned = new Set((currentData && currentData.sensors || []).map((s) => s.device_id));
      unpositionedDevices = items.filter((d) => !positioned.has(d.device_id));
    } catch (_e) {
      unpositionedDevices = [];
    }
    renderSensorList();
    renderKpis();
  }

  async function loadHistory() {
    if (!currentData) return;
    const robotsWithGps = (currentData.robots || []).filter((r) => r.gps && r.gps.location_available);
    const results = await Promise.allSettled(
      robotsWithGps.map((r) => api.robotLocations(r.robot_uid, { limit: 100 }))
    );
    const merged = [];
    results.forEach((res, idx) => {
      if (res.status !== "fulfilled") return;
      const uid = robotsWithGps[idx].robot_uid;
      (res.value.items || []).forEach((item) => merged.push(Object.assign({ robot_uid: uid }, item)));
    });
    currentHistory = merged;
    if (mapView && currentData) mapView.setData(currentData, currentHistory);
  }

  async function refreshMap(options = {}) {
    try {
      const mapData = await api.farmMap();
      applyData(mapData);
      await loadUnpositioned();
      if (options.reloadHistory !== false) await loadHistory();
      setNotice(null);
    } catch (e) {
      if (e.message === "unauthorized" && window.FarmTwinShowLogin) {
        window.FarmTwinShowLogin();
        return;
      }
      setNotice("Failed to load farm map data (M07).", true);
      setBadge("fault", "Map load failed");
    }
  }

  function scheduleRefresh() {
    if (refreshTimer) return;
    refreshTimer = setTimeout(async () => {
      refreshTimer = null;
      if (!active) return;
      await refreshMap({ reloadHistory: true });
    }, 350);
  }

  function handleLocationEvent(data) {
    if (!currentData || !data || data.type !== "location.updated") return;
    const robot = (currentData.robots || []).find((r) => r.robot_uid === data.robot_uid);
    if (!robot) return;
    const gps = {
      location_available: true,
      latitude: data.latitude,
      longitude: data.longitude,
      accuracy_meters: data.accuracy_meters,
      freshness: data.freshness || "fresh",
      received_at: data.received_at,
      device_timestamp: data.device_timestamp,
      age_seconds: 0,
      location_status: "online",
      fix_quality: "unknown",
    };
    robot.gps = gps;
    robot.connection_status = "online";
    robot.location_status = "online";
    robot.online = true;
    currentHistory = currentHistory.concat([{
      robot_uid: data.robot_uid,
      latitude: data.latitude,
      longitude: data.longitude,
      device_timestamp: data.device_timestamp,
      received_at: data.received_at,
    }]);
    const sig = stateSignature(currentData);
    lastRenderSignature = sig;
    if (mapView) mapView.setData(currentData, currentHistory);
    renderKpis();
    renderRobotList();
    if (selectedItem && selectedItem.kind === "robot" && selectedItem.id === data.robot_uid) {
      selectedItem.data = robot;
      renderInspector();
    }
  }

  function stopStream() {
    if (activeStream) {
      activeStream.close();
      activeStream = null;
    }
    if (refreshTimer) {
      clearTimeout(refreshTimer);
      refreshTimer = null;
    }
  }

  function connectStream() {
    stopStream();
    activeStream = api.streamFarmLocations({
      onStatus: (state, label) => setBadge(state, label),
      onSnapshot: (snap) => {
        hasConnectedOnce = true;
        applyData(snap);
        loadHistory();
      },
      onConnected: () => {
        if (hasConnectedOnce) refreshMap({ reloadHistory: true });
        hasConnectedOnce = true;
      },
      onEvent: (eventType, data) => {
        if (eventType === "location.updated") {
          handleLocationEvent(data);
        } else {
          scheduleRefresh();
        }
      },
      onFatal: (message) => {
        stopStream();
        setNotice(message, true);
      },
      onAuthError: () => {
        stopStream();
        if (window.FarmTwinShowLogin) window.FarmTwinShowLogin();
      },
    });
  }

  function ensureMap() {
    if (!mapView && el("mapContainer") && window.FarmGeoMap) {
      mapView = new window.FarmGeoMap(el("mapContainer"), { onSelect: selectOnMap });
      mapView.setLayers(layers);
    }
  }

  async function open() {
    active = true;
    ensureMap();
    selectedItem = null;
    lastRenderSignature = null;
    currentHistory = [];
    setNotice(null);
    setBadge("connecting", "Loading…");
    if (mapView) mapView.setData(null, []);
    await refreshMap();
    connectStream();
  }

  function close() {
    active = false;
    stopStream();
  }

  function initControls() {
    const inBtn = el("mapZoomIn");
    const outBtn = el("mapZoomOut");
    const resetBtn = el("mapReset");
    if (inBtn) inBtn.addEventListener("click", () => mapView && mapView.zoomBy(1.25));
    if (outBtn) outBtn.addEventListener("click", () => mapView && mapView.zoomBy(0.8));
    if (resetBtn) resetBtn.addEventListener("click", () => mapView && mapView.resetView());
    ["zones", "sensors", "robots", "history"].forEach((key) => {
      const box = el(`map_layer_${key}`);
      if (box) {
        box.addEventListener("change", () => {
          layers[key] = !!box.checked;
          if (mapView) mapView.setLayers(layers);
        });
      }
    });
    window.addEventListener("resize", () => {
      if (active && mapView) mapView.render();
    });
  }

  document.addEventListener("DOMContentLoaded", initControls);
  window.FarmMapApp = { open, close };
})();
