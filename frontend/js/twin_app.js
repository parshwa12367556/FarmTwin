/**
 * FarmTwin M11 — Real-Time Digital Twin Controller.
 *
 * Integrates seamlessly with the existing FarmTwin login, top navigation,
 * M01 auth tokens, and M11 read-only endpoints + interim SSE stream.
 */
(function () {
  const { api } = window.FarmTwinAPI;

  let mapView = null;
  let scene3d = null;
  let activeStream = null;
  let currentFarmId = null;
  let currentState = null;
  let currentHistory = [];
  let selectedItem = null;
  let activeViewMode = "split"; // split | 2d | 3d
  let refreshTimer = null;
  let layers = { zones: true, sensors: true, robots: true, history: true };
  let lastRenderSignature = null;
  let hasConnectedOnce = false;
  let twinActivity = [];

  function el(id) { return document.getElementById(id); }

  function esc(val) {
    return String(val ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function fmtVal(val, unit) {
    if (val === null || val === undefined) return "—";
    if (typeof val === "number") return `${Number.isInteger(val) ? val : val.toFixed(2)}${unit ? " " + unit : ""}`;
    return `${val}${unit ? " " + unit : ""}`;
  }

  function fmtTime(iso) {
    if (!iso) return "—";
    const d = new Date(iso);
    return Number.isNaN(d.getTime()) ? String(iso) : d.toLocaleString();
  }

  function badgeClass(status) {
    if (status === "online" || status === "fresh" || status === "available" || status === "connected") return "badge green";
    if (status === "stale" || status === "connecting" || status === "reconnecting") return "badge amber";
    if (status === "fault" || status === "invalid") return "badge red";
    return "badge grey";
  }

  function setStreamBadge(state, label) {
    const b = el("twinStreamBadge");
    if (!b) return;
    b.className = badgeClass(state);
    b.textContent = label || state;
  }

  function ensureRenderers() {
    if (!mapView && el("twinMapContainer") && window.FarmGeoMap) {
      mapView = new window.FarmGeoMap(el("twinMapContainer"), { onSelect: handleSelect });
    }
    if (!scene3d && el("twin3dContainer") && window.FarmTwin3D) {
      scene3d = new window.FarmTwin3D(el("twin3dContainer"), { onSelect: handleSelect });
    }
  }

  function applyViewMode(mode) {
    activeViewMode = mode;
    const grid = el("twinViewportGrid");
    if (grid) grid.dataset.mode = mode;
    document.querySelectorAll("[data-twin-view]").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.twinView === mode);
    });
    if (mapView) mapView.render();
    if (scene3d) scene3d.render();
  }

  function applyLayers() {
    if (mapView) mapView.setLayers(layers);
    if (scene3d) scene3d.setLayers(layers);
  }

  function handleSelect(selection) {
    selectedItem = selection;
    if (mapView) mapView.setSelected(selection);
    if (scene3d) scene3d.setSelected(selection);
    renderInspector();
  }

  function renderSummaryStrip() {
    if (!currentState) return;
    const f = currentState.farm;
    const robotsOnline = (currentState.robots || []).filter((r) => r.online).length;
    const sensorsPos = (currentState.sensors || []).filter((s) => s.position_available).length;
    const areaText = f.area_acres !== null && f.area_acres !== undefined
      ? `${f.area_acres.toFixed(2)} acres (${Math.round(f.area_sqm || 0)} m²)`
      : "—";

    const kpi = el("twinKpiStrip");
    if (kpi) {
      kpi.innerHTML = `
        <div class="twin-kpi"><span class="k-label">Farm</span><strong>${esc(f.farm_name)}</strong><span class="k-sub">${esc(f.status)} · rev ${esc(f.revision)}</span></div>
        <div class="twin-kpi"><span class="k-label">Area</span><strong>${esc(areaText)}</strong><span class="k-sub">${(currentState.zones || []).length} zone(s)</span></div>
        <div class="twin-kpi"><span class="k-label">Robots</span><strong>${robotsOnline} / ${(currentState.robots || []).length} online</strong><span class="k-sub">M02 / M06 / M07</span></div>
        <div class="twin-kpi"><span class="k-label">Sensors</span><strong>${sensorsPos} / ${(currentState.sensors || []).length} positioned</strong><span class="k-sub">M04 / M05</span></div>
        <div class="twin-kpi"><span class="k-label">Last Sync</span><strong>${esc(new Date(currentState.generated_at).toLocaleTimeString())}</strong><span class="k-sub">${esc(currentState.transport.status_label)}</span></div>
      `;
    }

    const modStrip = el("twinModulesStrip");
    if (modStrip) {
      modStrip.innerHTML = (currentState.modules || [])
        .map((m) => `<span class="${badgeClass(m.status)}" title="${esc(m.reason || m.name)}">${esc(m.module)}: ${esc(m.status)}</span>`)
        .join("");
    }

    renderHealthBanner();
    renderEquipment();
  }

  function renderHealthBanner() {
    const banner = el("twinHealthBanner");
    if (!banner || !currentState) return;
    const robots = currentState.robots || [];
    const sensors = currentState.sensors || [];
    const faults = robots.filter((r) => r.connection_status === "fault" || r.emergency_stop_active || r.obstacle_stop_active).length;
    const offline = robots.filter((r) => r.connection_status === "offline").length;
    const stale = sensors.filter((s) => s.freshness === "stale" || s.connection_status === "stale").length;
    const noData = sensors.filter((s) => s.freshness === "no_data").length;

    let level = "good";
    let title = "Farm systems healthy";
    if (faults > 0) {
      level = "critical";
      title = `${faults} robot fault${faults === 1 ? "" : "s"} need attention`;
    } else if (offline > 0 || stale > 0) {
      level = "warning";
      title = "Some systems require attention";
    } else if (robots.length === 0 && sensors.length === 0) {
      level = "warning";
      title = "Farm boundary is registered";
    }

    const detail = [
      `${robots.filter((r) => r.online).length}/${robots.length} robots online`,
      `${sensors.filter((s) => s.freshness === "fresh").length}/${sensors.length} sensors fresh`,
      noData ? `${noData} sensor${noData === 1 ? "" : "s"} without data` : "no sensor gaps",
    ].join(" · ");
    banner.className = `twin-health-banner ${level}`;
    banner.innerHTML = `
      <div class="health-main"><span class="dot ${level === "good" ? "green" : "orange"}"></span><strong>${esc(title)}</strong></div>
      <div class="twin-health-detail">${esc(detail)}</div>
    `;
  }

  function renderEquipment() {
    const box = el("twinEquipmentList");
    if (!box || !currentState) return;
    const equipment = currentState.equipment || [];
    if (!equipment.length) {
      box.innerHTML = `<div class="muted small">No equipment records registered.</div>`;
      return;
    }
    box.innerHTML = equipment.map((item) => `
      <div class="twin-equipment-row">
        <div><strong>${esc(item.name)}</strong><small>${esc(item.details)} · ${esc(item.source_module)}</small></div>
        <span class="${badgeClass(item.status)}">${esc(item.status.replace("_", " "))}</span>
      </div>
    `).join("");
  }

  function renderActivity() {
    const feed = el("twinActivityFeed");
    if (!feed) return;
    if (!twinActivity.length) {
      feed.innerHTML = `<div class="muted small">Waiting for live farm events…</div>`;
      return;
    }
    feed.innerHTML = twinActivity.slice(0, 12).map((item) => `
      <div class="twin-event">
        <span class="dot ${item.level === "error" ? "orange" : "green"}"></span>
        <div><strong>${esc(item.title)}</strong><div class="muted tiny">${esc(item.detail)}</div></div>
        <time class="twin-event-time">${esc(item.time)}</time>
      </div>
    `).join("");
  }

  function addActivity(title, detail, level = "info") {
    twinActivity.unshift({
      title,
      detail,
      level,
      time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" }),
    });
    twinActivity = twinActivity.slice(0, 20);
    renderActivity();
  }

  function renderHistoryChart() {
    const chart = el("twinHistoryChart");
    const summary = el("twinHistorySummary");
    if (!chart) return;
    if (!currentHistory.length) {
      chart.innerHTML = `<div class="muted small" style="padding:14px;">No GPS history is available yet.</div>`;
      if (summary) summary.textContent = "0 points";
      return;
    }
    if (summary) summary.textContent = `${currentHistory.length} recorded point${currentHistory.length === 1 ? "" : "s"}`;

    const ordered = currentHistory
      .filter((p) => Number.isFinite(p.latitude) && Number.isFinite(p.longitude))
      .slice()
      .sort((a, b) => new Date(a.device_timestamp) - new Date(b.device_timestamp));
    if (!ordered.length) {
      chart.innerHTML = `<div class="muted small" style="padding:14px;">No GPS coordinates available.</div>`;
      return;
    }
    const width = 720;
    const height = 180;
    const pad = 24;
    const lats = ordered.map((p) => p.latitude);
    const lons = ordered.map((p) => p.longitude);
    const latMin = Math.min(...lats), latMax = Math.max(...lats);
    const lonMin = Math.min(...lons), lonMax = Math.max(...lons);
    const spanLat = latMax - latMin || 0.000001;
    const spanLon = lonMax - lonMin || 0.000001;
    const points = ordered.map((p, index) => {
      const x = pad + ((p.longitude - lonMin) / spanLon) * (width - pad * 2);
      const y = height - pad - ((p.latitude - latMin) / spanLat) * (height - pad * 2);
      return { x, y, index, point: p };
    });
    const polyline = points.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");
    const circles = points.map((p) => `
      <circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="4" fill="#58a6ff">
        <title>${esc(fmtTime(p.point.device_timestamp))}: ${esc(p.point.latitude)}, ${esc(p.point.longitude)}</title>
      </circle>
    `).join("");
    chart.innerHTML = `
      <svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Robot GPS trend">
        <rect x="0" y="0" width="${width}" height="${height}" fill="#0d1117"/>
        ${[0,1,2,3].map((n) => `<line x1="${pad}" y1="${pad + n * 40}" x2="${width-pad}" y2="${pad + n * 40}" stroke="#30363d" stroke-width="1"/>`).join("")}
        <polyline points="${polyline}" fill="none" stroke="#a371f7" stroke-width="2.5"/>
        ${circles}
      </svg>
    `;
  }

  function renderUnpositionedSensors() {
    const box = el("twinUnpositionedBox");
    if (!box || !currentState) return;
    const missing = (currentState.sensors || []).filter((s) => !s.position_available);
    if (!missing.length) {
      box.innerHTML = `<div class="muted small">All registered sensors have physical M07 positions.</div>`;
      return;
    }
    box.innerHTML = missing.map((s) => `
      <button type="button" class="twin-chip-btn" data-select-sensor="${esc(s.device_id)}">
        <span>${esc(s.device_name || s.device_id)}</span>
        <span class="${badgeClass(s.freshness)}">${esc(s.freshness)}</span>
      </button>
    `).join("");
    box.querySelectorAll("[data-select-sensor]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const sensor = (currentState.sensors || []).find((x) => x.device_id === btn.dataset.selectSensor);
        if (sensor) handleSelect({ kind: "sensor", id: sensor.device_id, data: sensor });
      });
    });
  }

  function renderQuickLists() {
    const listBox = el("twinRobotList");
    if (listBox && currentState) {
      if (!(currentState.robots || []).length) {
        listBox.innerHTML = `<div class="muted small">No authorized robots registered.</div>`;
      } else {
        listBox.innerHTML = currentState.robots.map((r) => `
          <button type="button" class="twin-chip-btn" data-select-robot="${esc(r.robot_uid)}">
            <span>🤖 ${esc(r.name || r.robot_uid)}</span>
            <span class="${badgeClass(r.connection_status)}">${esc(r.connection_status)}</span>
          </button>
        `).join("");
        listBox.querySelectorAll("[data-select-robot]").forEach((btn) => {
          btn.addEventListener("click", () => {
            const robot = (currentState.robots || []).find((x) => x.robot_uid === btn.dataset.selectRobot);
            if (robot) handleSelect({ kind: "robot", id: robot.robot_uid, data: robot });
          });
        });
      }
    }
  }

  function renderInspector() {
    const panel = el("twinInspectorBody");
    if (!panel) return;
    if (!selectedItem) {
      panel.innerHTML = `<div class="muted small">Select a robot, component, sensor, or zone on the 2D map or 3D scene to inspect live backend data.</div>`;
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

    if (selectedItem.kind === "sensor") {
      const s = selectedItem.data;
      const readingsHtml = (s.readings || []).length
        ? s.readings.map((r) => `
            <div class="insp-reading">
              <span>${esc(r.label)} <em class="muted">(${esc(r.source_module)})</em></span>
              <strong>${esc(fmtVal(r.value, r.unit))}</strong>
              <span class="${badgeClass(r.freshness)}">${esc(r.freshness)}</span>
              <div class="muted tiny">Recorded: ${esc(fmtTime(r.recorded_at))} · Source: ${esc(r.source || "—")}</div>
            </div>
          `).join("")
        : `<div class="muted small">No telemetry readings recorded yet.</div>`;
      const posText = s.position_available
        ? `${s.latitude.toFixed(6)}, ${s.longitude.toFixed(6)} (${esc(s.position_status || "draft")})`
        : "Position not registered (not placed on map/3D)";
      panel.innerHTML = `
        <h3>Sensor: ${esc(s.device_name || s.device_id)}</h3>
        <div class="insp-grid">
          <div><span>Device ID</span><strong>${esc(s.device_id)}</strong></div>
          <div><span>Connectivity</span><span class="${badgeClass(s.connection_status)}">${esc(s.connection_status)}</span></div>
          <div><span>Freshness</span><span class="${badgeClass(s.freshness)}">${esc(s.freshness)}</span></div>
          <div><span>Zone</span><strong>${esc(s.farm_zone_name || "Unassigned")}</strong></div>
          <div><span>Position</span><strong>${esc(posText)}</strong></div>
          <div><span>Last Seen</span><strong>${esc(fmtTime(s.last_seen_at))}</strong></div>
        </div>
        <h4>Latest Readings</h4>
        ${readingsHtml}
      `;
      return;
    }

    if (selectedItem.kind === "robot" || selectedItem.kind === "component") {
      const robot = selectedItem.kind === "robot" ? selectedItem.data : selectedItem.data.robot;
      const compHeader = selectedItem.kind === "component"
        ? `<div class="insp-comp-banner"><strong>Component:</strong> ${esc(selectedItem.data.name)} (${esc(selectedItem.data.source_module)}) — <span class="${badgeClass(selectedItem.data.status)}">${esc(selectedItem.data.status)}</span><div class="muted tiny">${esc(selectedItem.data.details || "")}</div></div>`
        : "";
      const gps = robot.gps || {};
      const sub = robot.subsystems || {};
      let gpsText = "No GPS fix available (M07 has no location record)";
      if (gps.location_available) {
        const coords = `${gps.latitude.toFixed(6)}, ${gps.longitude.toFixed(6)} (±${gps.accuracy_meters ?? "—"} m)`;
        gpsText = gps.freshness === "fresh"
          ? coords
          : `Last known position (${gps.freshness}): ${coords}`;
      }
      panel.innerHTML = `
        ${compHeader}
        <h3>Robot: ${esc(robot.name || robot.robot_uid)}</h3>
        <div class="insp-grid">
          <div><span>Robot UID</span><strong>${esc(robot.robot_uid)}</strong></div>
          <div><span>Device ID</span><strong>${esc(robot.device_id || "Unassociated")}</strong></div>
          <div><span>Connection</span><span class="${badgeClass(robot.connection_status)}">${esc(robot.connection_status)}</span></div>
          <div><span>Movement State</span><strong>${esc(robot.movement_state)}</strong></div>
          <div><span>Direction</span><strong>${esc(robot.direction || "—")}</strong></div>
          <div><span>Speed</span><strong>${robot.speed_mps !== null && robot.speed_mps !== undefined ? robot.speed_mps + " m/s" : (robot.speed_percent !== null && robot.speed_percent !== undefined ? robot.speed_percent + "%" : "—")}</strong></div>
          <div><span>GPS Position</span><strong>${esc(gpsText)}</strong></div>
          <div><span>GPS Freshness</span><span class="${badgeClass(gps.freshness)}">${esc(gps.freshness)}</span></div>
          <div><span>Last Comm</span><strong>${esc(fmtTime(robot.last_communication_at))}</strong></div>
          <div><span>GPS Timestamp</span><strong>${esc(fmtTime(gps.device_timestamp))}</strong></div>
          <div><span>Pump Status (M08)</span><span class="badge grey">${esc(sub.pump_status || "not_integrated")}</span></div>
          <div><span>Tank Level (M09)</span><span class="badge grey">${sub.tank_level_percent !== null ? esc(sub.tank_level_percent + "%") : "not_integrated"}</span></div>
          <div><span>Flow Rate (M09)</span><span class="badge grey">${sub.flow_rate_lpm !== null ? esc(sub.flow_rate_lpm + " L/min") : "not_integrated"}</span></div>
          <div><span>Battery (M10)</span><span class="badge grey">${sub.battery_percent !== null ? esc(sub.battery_percent + "%") : "not_integrated"}</span></div>
          <div><span>Solar (M10)</span><span class="badge grey">${esc(sub.solar_charging_status || "not_integrated")}</span></div>
          <div><span>Safety/Fault (M17)</span><span class="badge grey">${esc(robot.emergency_stop_active ? "E-STOP ACTIVE" : (robot.obstacle_stop_active ? "OBSTACLE STOP" : "not_integrated"))}</span></div>
        </div>
        <div class="muted small insp-note">🔒 ${esc(robot.control_workflow_note)}</div>
      `;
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
          <div><span>Utara No.</span><strong>${esc(f.utara_number || "—")}</strong></div>
          <div><span>Updated</span><strong>${esc(fmtTime(f.updated_at))}</strong></div>
        </div>
      `;
    }
  }

  function stateSignature(state) {
    // Cheap structural signature: skip full map/3D rebuilds when nothing that
    // is drawn changed (duplicate events, sync hints, repeated snapshots).
    return JSON.stringify({
      f: state.farm ? [state.farm.revision, state.farm.updated_at, state.farm.status] : null,
      z: (state.zones || []).map((z) => [z.zone_id, z.status, z.sensor_ids]),
      r: (state.robots || []).map((r) => [
        r.robot_uid,
        r.connection_status,
        r.movement_state,
        r.gps ? [r.gps.freshness, r.gps.received_at, r.gps.latitude, r.gps.longitude] : null,
      ]),
      s: (state.sensors || []).map((s) => [
        s.device_id,
        s.freshness,
        s.connection_status,
        s.last_reading_at,
        s.position_available,
      ]),
    });
  }

  function applyState(state) {
    currentState = state;
    ensureRenderers();
    const signature = stateSignature(state);
    if (signature !== lastRenderSignature) {
      lastRenderSignature = signature;
      if (mapView) mapView.setData(state, currentHistory);
      if (scene3d) scene3d.setData(state);
    }
    renderSummaryStrip();
    renderUnpositionedSensors();
    renderQuickLists();
    renderHistoryChart();
    // Refresh selected item's live data reference
    if (selectedItem) {
      if (selectedItem.kind === "robot") {
        const updated = (state.robots || []).find((r) => r.robot_uid === selectedItem.id);
        if (updated) selectedItem.data = updated;
      } else if (selectedItem.kind === "sensor") {
        const updated = (state.sensors || []).find((s) => s.device_id === selectedItem.id);
        if (updated) selectedItem.data = updated;
      } else if (selectedItem.kind === "zone") {
        const updated = (state.zones || []).find((z) => z.zone_id === selectedItem.id);
        if (updated) selectedItem.data = updated;
      }
      renderInspector();
    }
  }

  async function loadHistory(farmId) {
    try {
      const res = await api.twinFarmHistory(farmId, { limit: 100 });
      currentHistory = res.items || [];
      if (mapView && currentState) mapView.setData(currentState, currentHistory);
      renderHistoryChart();
      if (currentHistory.length) {
        addActivity("GPS history refreshed", `${currentHistory.length} recent position records available`);
      }
    } catch (_e) {
      currentHistory = [];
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

  function scheduleIncrementalRefresh() {
    if (refreshTimer || !currentFarmId) return;
    refreshTimer = setTimeout(async () => {
      refreshTimer = null;
      if (!currentFarmId) return;
      try {
        const freshState = await api.twinFarmState(currentFarmId);
        applyState(freshState);
        await loadHistory(currentFarmId);
      } catch (_e) {}
    }, 350);
  }

  function connectFarm(farmId) {
    stopStream();
    currentFarmId = farmId;
    selectedItem = null;
    currentHistory = [];
    twinActivity = [];
    renderActivity();
    lastRenderSignature = null;
    hasConnectedOnce = false;
    renderInspector();
    loadHistory(farmId);

    activeStream = api.streamTwinFarm(farmId, {
      onStatus: (state, label) => setStreamBadge(state, label),
      onSnapshot: (snap) => applyState(snap),
      onEvent: (eventType, payload) => {
        const labels = {
          "location.updated": "Robot location updated",
          "boundary.updated": "Farm boundary updated",
          "zone.updated": "Farm zone updated",
          "sensor_position.updated": "Sensor position updated",
          "soil.updated": "Soil telemetry received",
          "environment.updated": "Environmental telemetry received",
        };
        addActivity(labels[eventType] || "Digital Twin updated", payload.device_id || payload.robot_uid || payload.farm_id ? `Record: ${payload.device_id || payload.robot_uid || `Farm ${payload.farm_id}`}` : "Live backend event");
        scheduleIncrementalRefresh();
      },
      onSync: () => scheduleIncrementalRefresh(),
      onConnected: () => {
        // Reconnected: resync so a backend restart or dropped events cannot
        // leave stale client state on screen.
        if (hasConnectedOnce) scheduleIncrementalRefresh();
        hasConnectedOnce = true;
      },
      onFatal: (message) => {
        stopStream();
        const emptyMsg = el("twinEmptyNotice");
        if (emptyMsg) {
          emptyMsg.textContent = message;
          emptyMsg.classList.remove("hidden");
        }
      },
      onAuthError: () => {
        stopStream();
        if (window.FarmTwinShowLogin) window.FarmTwinShowLogin();
      },
    });
  }

  async function openTwinView() {
    ensureRenderers();
    applyViewMode(activeViewMode);
    const select = el("twinFarmSelect");
    const emptyMsg = el("twinEmptyNotice");
    try {
      const farmsResp = await api.twinFarms();
      const farms = farmsResp.items || [];
      if (select) {
        select.innerHTML = farms.length
          ? farms.map((f) => `<option value="${f.farm_id}">${esc(f.farm_name)} (rev ${f.revision})</option>`).join("")
          : `<option value="">No registered farms</option>`;
      }
      if (!farms.length) {
        stopStream();
        setStreamBadge("unknown", "No farm boundary registered");
        if (emptyMsg) emptyMsg.classList.remove("hidden");
        currentState = null;
        if (mapView) mapView.setData(null, []);
        if (scene3d) scene3d.setData(null);
        return;
      }
      if (emptyMsg) emptyMsg.classList.add("hidden");
      const chosen = currentFarmId && farms.some((f) => f.farm_id === currentFarmId)
        ? currentFarmId
        : farms[0].farm_id;
      if (select) select.value = String(chosen);
      connectFarm(chosen);
    } catch (e) {
      setStreamBadge("fault", "Failed to load farms");
      if (e.message === "unauthorized" && window.FarmTwinShowLogin) window.FarmTwinShowLogin();
    }
  }

  function initControls() {
    const select = el("twinFarmSelect");
    if (select) {
      select.addEventListener("change", () => {
        const id = parseInt(select.value, 10);
        if (Number.isFinite(id)) connectFarm(id);
      });
    }
    document.querySelectorAll("[data-twin-view]").forEach((btn) => {
      btn.addEventListener("click", () => applyViewMode(btn.dataset.twinView));
    });
    const mapZoomIn = el("twinMapZoomIn");
    const mapZoomOut = el("twinMapZoomOut");
    const mapReset = el("twinMapReset");
    const d3ZoomIn = el("twin3dZoomIn");
    const d3ZoomOut = el("twin3dZoomOut");
    const d3Reset = el("twin3dReset");
    if (mapZoomIn) mapZoomIn.addEventListener("click", () => mapView && mapView.zoomBy(1.25));
    if (mapZoomOut) mapZoomOut.addEventListener("click", () => mapView && mapView.zoomBy(0.8));
    if (mapReset) mapReset.addEventListener("click", () => mapView && mapView.resetView());
    if (d3ZoomIn) d3ZoomIn.addEventListener("click", () => scene3d && scene3d.zoomBy(0.82));
    if (d3ZoomOut) d3ZoomOut.addEventListener("click", () => scene3d && scene3d.zoomBy(1.22));
    if (d3Reset) d3Reset.addEventListener("click", () => scene3d && scene3d.resetCamera());

    ["zones", "sensors", "robots", "history"].forEach((key) => {
      const box = el(`layer_${key}`);
      if (box) {
        box.addEventListener("change", () => {
          layers[key] = !!box.checked;
          applyLayers();
        });
      }
    });
  }

  document.addEventListener("DOMContentLoaded", initControls);
  window.FarmTwinApp = { open: openTwinView, close: stopStream };
})();
