(function () {
  const { api } = window.FarmTwinAPI;
  let active = false;
  let pollHandle = null;
  let activeTab = "overview";
  let initialized = false;
  let alertRulesCache = [];

  function esc(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function fmt(value) {
    if (value === null || value === undefined || value === "") return "—";
    if (typeof value === "number") return Number.isInteger(value) ? String(value) : value.toFixed(2);
    return String(value);
  }

  function time(value) {
    if (!value) return "—";
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? String(value) : date.toLocaleString();
  }

  function badge(status) {
    const key = String(status || "").toLower();
    if (["available", "connected", "synced", "completed", "active", "sent", "charged", "charging"].includes(key)) return "badge green";
    if (["warning", "stale", "pending", "acknowledged", "draft", "not_integrated", "not integrated"].includes(key)) return "badge amber";
    if (["critical", "fault", "emergency", "failed", "offline", "rejected", "degraded", "cleared"].includes(key)) return "badge red";
    return "badge grey";
  }

  function el(id) {
    return document.getElementById(id);
  }

  function showMessage(message, level = "success") {
    const box = el("operationsMessage");
    if (!box) return;
    box.textContent = message;
    box.className = `operations-message ${level}`;
    box.classList.remove("hidden");
  }

  function clearMessage() {
    const box = el("operationsMessage");
    if (box) box.classList.add("hidden");
  }

  function kpi(label, value, sub = "") {
    return `<div class="operations-kpi"><span>${esc(label)}</span><strong>${esc(fmt(value))}</strong><small>${esc(sub)}</small></div>`;
  }

  async function settled(call) {
    try {
      return { ok: true, value: await call };
    } catch (error) {
      return { ok: false, error };
    }
  }

  async function loadDevices() {
    const result = await settled(api.deviceOverview());
    if (!result.ok) return [];
    return result.value.items || [];
  }

  async function populateDeviceSelects() {
    const devices = await loadDevices();
    const selects = ["irrigationDeviceSelect", "irrigationScheduleDeviceSelect", "waterDeviceSelect", "powerDeviceSelect"];
    selects.forEach((id) => {
      const select = el(id);
      if (!select) return;
      select.innerHTML = devices.length
        ? devices.map((device) => `<option value="${esc(device.device_id)}">${esc(device.name || device.device_id)} (${esc(device.device_id)})</option>`).join("")
        : `<option value="">No devices available</option>`;
    });
  }

  async function loadOverview() {
    const [alerts, reports, integration, devices, faults] = await Promise.all([
      settled(api.alerts(50)),
      settled(api.reports()),
      settled(api.integrationStatus()),
      settled(api.deviceOverview()),
      settled(api.faults()),
    ]);

    const alertItems = alerts.ok ? alerts.value.items || [] : [];
    const reportItems = reports.ok ? reports.value.items || [] : [];
    const deviceItems = devices.ok ? devices.value.items || [] : [];
    const faultItems = faults.ok ? faults.value.items || [] : [];
    const openAlerts = alertItems.filter((item) => item.status !== "cleared");
    const onlineDevices = deviceItems.filter((item) => item.online).length;

    el("operationsOverviewKpis").innerHTML =
      kpi("Devices", deviceItems.length, `${onlineDevices} online`) +
      kpi("Open alerts", openAlerts.length, `${alertItems.filter((item) => item.severity === "critical").length} critical`) +
      kpi("Active faults", faultItems.filter((item) => item.status === "active").length, "Safety M17") +
      kpi("Reports", reportItems.length, "M15 exports");

    const integrationChecks = integration.ok ? integration.value.checks || {} : {};
    el("operationsReadiness").innerHTML = Object.entries({
      "M08 Irrigation": "available",
      "M09 Water": "available",
      "M10 Power": "available",
      "M12 IoT": integrationChecks.mqtt === "not_integrated" ? "not_integrated" : "available",
      "M13 Alerts": "available",
      "M14 Analytics": "available",
      "M15 Reports": "available",
      "M16 Settings": "available",
      "M17 Safety": "available",
      "M18 Integration": "available",
      "M19-M22 AI": integrationChecks.ai || "rule_engine_available",
    }).map(([name, status]) =>
      `<div class="operations-row"><strong>${esc(name)}</strong><span class="${badge(status)}">${esc(status.replace(/_/g, " "))}</span></div>`
    ).join("");

    el("operationsOverviewAlerts").innerHTML = openAlerts.length
      ? openAlerts.slice(0, 6).map((item) =>
          `<div class="operations-row"><div><strong>${esc(item.message)}</strong><small>${esc(item.module)} · ${esc(item.category)} · ${esc(time(item.triggered_at))}</small></div><span class="${badge(item.severity)}">${esc(item.severity)}</span></div>`
        ).join("")
      : `<div class="operations-empty">No open alerts.</div>`;

    el("operationsOverviewReports").innerHTML = reportItems.length
      ? reportItems.slice(0, 6).map((item) =>
          `<div class="operations-row"><div><strong>${esc(item.report_type)}</strong><small>${esc(item.format)} · ${esc(time(item.created_at))}</small></div><span class="${badge(item.status)}">${esc(item.status)}</span></div>`
        ).join("")
      : `<div class="operations-empty">No reports generated.</div>`;
  }

  async function loadIrrigation() {
    const select = el("irrigationDeviceSelect");
    if (!select || !select.value) return;
    const scheduleSelect = el("irrigationScheduleDeviceSelect");
    if (scheduleSelect && !scheduleSelect.value) scheduleSelect.value = select.value;
    const [result, schedules] = await Promise.all([
      settled(api.irrigationEvents(select.value)),
      settled(api.irrigationSchedules(select.value)),
    ]);
    const box = el("irrigationEvents");
    if (!result.ok) {
      box.textContent = "Unable to load irrigation events.";
      return;
    }
    const items = result.value.items || [];
    box.innerHTML = items.length
      ? items.map((item) =>
          `<div class="operations-row"><div><strong>${esc(item.action)} · ${esc(item.mode)}</strong><small>${esc(time(item.created_at))}${item.duration_seconds ? ` · ${esc(item.duration_seconds)} seconds` : ""}</small></div><span class="${badge(item.status)}">${esc(item.status)}</span></div>`
        ).join("")
      : `<div class="operations-empty">No irrigation events recorded.</div>`;

    const scheduleBox = el("irrigationSchedules");
    if (scheduleBox) {
      if (!schedules.ok) {
        scheduleBox.textContent = "Unable to load schedules.";
      } else {
        const items = schedules.value.items || [];
        scheduleBox.innerHTML = items.length
          ? items.map((item) =>
              `<div class="operations-row"><div><strong>${esc(item.name)}</strong><small>${esc(item.start_time_utc)} · ${esc(item.duration_seconds)} seconds · ${esc(item.days_of_week)}</small></div><span class="${badge(item.enabled ? "active" : "disabled")}">${item.enabled ? "enabled" : "disabled"}</span></div>`
            ).join("")
          : `<div class="operations-empty">No irrigation schedules recorded.</div>`;
      }
    }
  }

  async function loadWater() {
    const deviceId = el("waterDeviceSelect")?.value;
    const box = el("waterStatus");
    if (!deviceId) return;
    const result = await settled(api.waterLatest(deviceId));
    if (!result.ok) {
      box.textContent = "Unable to load water status.";
      return;
    }
    const tank = result.value.tank;
    const flow = result.value.flow;
    box.innerHTML =
      kpi("Tank level", tank?.tank_level_percent, tank ? time(tank.recorded_at) : "No reading") +
      kpi("Water", tank?.water_liters, tank?.tank_capacity_liters ? `of ${tank.tank_capacity_liters} L` : "Liters") +
      kpi("Flow", flow?.flow_rate_lpm, flow ? time(flow.recorded_at) : "No reading");
  }

  async function loadPower() {
    const deviceId = el("powerDeviceSelect")?.value;
    const box = el("powerStatus");
    if (!deviceId) return;
    const result = await settled(api.powerLatest(deviceId));
    if (!result.ok) {
      box.textContent = "Unable to load power status.";
      return;
    }
    const reading = result.value.reading;
    box.innerHTML =
      kpi("Battery", reading?.battery_percent, reading ? time(reading.recorded_at) : "No reading") +
      kpi("Voltage", reading?.battery_voltage, "Battery volts") +
      kpi("Solar", reading?.solar_charging ? "Charging" : "Idle", reading?.solar_voltage ? `${reading.solar_voltage} V` : "No solar reading");
  }

  async function loadAlerts() {
    const [alerts, faults, notifications, rules] = await Promise.all([
      settled(api.alerts(100)),
      settled(api.faults()),
      settled(api.notifications()),
      settled(api.alertRules()),
    ]);
    const alertBox = el("alertsList");
    const faultBox = el("faultsList");
    if (alerts.ok) {
      const items = alerts.value.items || [];
      alertBox.innerHTML = items.length
        ? items.map((item) =>
            `<div class="operations-row"><div><strong>${esc(item.message)}</strong><small>${esc(item.module)} · ${esc(item.category)} · ${esc(time(item.triggered_at))}</small></div><div class="operations-actions">${item.status !== "cleared" ? `<button type="button" class="twin-btn" data-alert-ack="${esc(item.id)}">Acknowledge</button><button type="button" class="twin-btn" data-alert-clear="${esc(item.id)}">Clear</button>` : `<span class="${badge(item.status)}">${esc(item.status)}</span>`}</div></div>`
          ).join("")
        : `<div class="operations-empty">No alerts recorded.</div>`;
      alertBox.querySelectorAll("[data-alert-ack]").forEach((button) => button.addEventListener("click", () => changeAlert(button.dataset.alertAck, "acknowledged")));
      alertBox.querySelectorAll("[data-alert-clear]").forEach((button) => button.addEventListener("click", () => changeAlert(button.dataset.alertClear, "cleared")));
    } else {
      alertBox.textContent = "Unable to load alerts.";
    }
    if (faults.ok) {
      const items = faults.value.items || [];
      faultBox.innerHTML = items.length
        ? items.map((item) =>
            `<div class="operations-row"><div><strong>${esc(item.fault_type)}</strong><small>${esc(item.description)} · ${esc(time(item.detected_at))}</small></div><div class="operations-actions">${item.status === "active" ? `<button type="button" class="twin-btn" data-fault-resolve="${esc(item.id)}">Resolve</button>` : `<span class="${badge(item.status)}">${esc(item.status)}</span>`}</div></div>`
          ).join("")
        : `<div class="operations-empty">No safety faults recorded.</div>`;
      faultBox.querySelectorAll("[data-fault-resolve]").forEach((button) => button.addEventListener("click", () => resolveFault(button.dataset.faultResolve)));
    } else {
      faultBox.textContent = "Unable to load faults.";
    }

    const notificationBox = el("notificationsList");
    if (notificationBox) {
      if (notifications.ok) {
        const items = notifications.value.items || [];
        notificationBox.innerHTML = items.length
          ? items.map((item) =>
              `<div class="operations-row"><div><strong>Alert ${esc(item.alert_id)}</strong><small>${esc(item.channel)} · ${esc(time(item.created_at))}</small></div>${item.status === "read" ? `<span class="${badge("completed")}">read</span>` : `<button type="button" class="twin-btn" data-notification-read="${esc(item.id)}">Mark read</button>`}</div>`
            ).join("")
          : `<div class="operations-empty">No notifications.</div>`;
        notificationBox.querySelectorAll("[data-notification-read]").forEach((button) =>
          button.addEventListener("click", () => markNotificationRead(button.dataset.notificationRead))
        );
      } else {
        notificationBox.textContent = "Unable to load notifications.";
      }
    }

    const rulesBox = el("alertRulesList");
    if (rulesBox) {
      if (rules.ok) {
        const items = rules.value.items || [];
        alertRulesCache = items;
        rulesBox.innerHTML = items.length
          ? items.map((item) =>
              `<div class="operations-row"><div><strong>${esc(item.name)}</strong><small>${esc(item.module)} · ${esc(item.metric)} ${esc(item.operator)} ${esc(item.threshold_value)} · ${esc(item.cooldown_seconds)}s cooldown</small></div><div class="operations-actions"><button type="button" class="twin-btn" data-rule-toggle="${esc(item.id)}">${item.enabled ? "Disable" : "Enable"}</button><button type="button" class="twin-btn" data-rule-delete="${esc(item.id)}">Delete</button></div></div>`
            ).join("")
          : `<div class="operations-empty">No alert rules configured.</div>`;
        rulesBox.querySelectorAll("[data-rule-toggle]").forEach((button) =>
          button.addEventListener("click", () => toggleAlertRule(button.dataset.ruleToggle))
        );
        rulesBox.querySelectorAll("[data-rule-delete]").forEach((button) =>
          button.addEventListener("click", () => deleteAlertRule(button.dataset.ruleDelete))
        );
      } else {
        rulesBox.textContent = "Unable to load alert rules.";
      }
    }
  }

  async function changeAlert(id, status) {
    try {
      await api.updateAlert(id, status);
      showMessage(`Alert ${status}.`);
      await Promise.all([loadAlerts(), loadOverview()]);
    } catch (error) {
      showMessage(error.message || "Unable to update alert.", "error");
    }
  }

  async function markNotificationRead(id) {
    try {
      await api.markNotificationRead(id);
      showMessage("Notification marked as read.");
      await loadAlerts();
    } catch (error) {
      showMessage(error.message || "Unable to update notification.", "error");
    }
  }

  async function toggleAlertRule(id) {
    const rule = alertRulesCache.find((item) => String(item.id) === String(id));
    if (!rule) return;
    try {
      await api.updateAlertRule(id, {
        name: rule.name,
        module: rule.module,
        metric: rule.metric,
        operator: rule.operator,
        threshold_value: rule.threshold_value,
        severity: rule.severity,
        cooldown_seconds: rule.cooldown_seconds,
        enabled: !rule.enabled,
      });
      showMessage(`Alert rule ${rule.enabled ? "disabled" : "enabled"}.`);
      await loadAlerts();
    } catch (error) {
      showMessage(error.message || "Unable to update alert rule.", "error");
    }
  }

  async function deleteAlertRule(id) {
    if (!window.confirm("Delete this alert rule?")) return;
    try {
      await api.deleteAlertRule(id);
      showMessage("Alert rule deleted.");
      await loadAlerts();
    } catch (error) {
      showMessage(error.message || "Unable to delete alert rule.", "error");
    }
  }

  async function resolveFault(id) {
    const note = window.prompt("Resolution note:", "Resolved after inspection");
    if (!note) return;
    try {
      await api.resolveFault(id, note);
      showMessage("Safety fault resolved.");
      await Promise.all([loadAlerts(), loadOverview()]);
    } catch (error) {
      showMessage(error.message || "Unable to resolve fault.", "error");
    }
  }

  async function loadReports() {
    const result = await settled(api.reports());
    const box = el("reportsList");
    if (!result.ok) {
      box.textContent = "Unable to load reports.";
      return;
    }
    const items = result.value.items || [];
    box.innerHTML = items.length
      ? items.map((item) =>
          `<div class="operations-row"><div><strong>${esc(item.report_type)}</strong><small>${esc(item.format)} · ${esc(item.status)} · ${esc(time(item.created_at))}</small></div>${item.status === "completed" ? `<button type="button" class="twin-btn" data-download-report="${esc(item.report_uid)}">Download</button>` : ""}</div>`
        ).join("")
      : `<div class="operations-empty">No report jobs.</div>`;
    box.querySelectorAll("[data-download-report]").forEach((button) => button.addEventListener("click", () => downloadReport(button.dataset.downloadReport)));
  }

  async function downloadReport(reportUid) {
    try {
      const blob = await api.downloadReport(reportUid);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `${reportUid}.download`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (error) {
      showMessage(error.message || "Unable to download report.", "error");
    }
  }

  async function loadAnalytics() {
    const [aggregates, retention] = await Promise.all([settled(api.analyticsAggregates()), settled(api.retentionPolicies())]);
    const aggregateBox = el("analyticsAggregates");
    if (aggregates.ok) {
      const items = aggregates.value.items || [];
      aggregateBox.innerHTML = items.length
        ? items.map((item) => `<div class="operations-row"><div><strong>${esc(item.metric_group)} · ${esc(item.bucket_type)}</strong><small>${esc(time(item.bucket_start))} · ${esc(item.sample_count)} samples</small></div><span class="${badge(item.source)}">${esc(item.source)}</span></div>`).join("")
        : `<div class="operations-empty">No telemetry aggregates available.</div>`;
    } else aggregateBox.textContent = "Unable to load aggregates.";

    const retentionBox = el("retentionPolicies");
    if (retention.ok) {
      const items = retention.value.items || [];
      retentionBox.innerHTML = items.length
        ? items.map((item) => `<div class="operations-row"><div><strong>${esc(item.table_name)}</strong><small>${esc(item.retention_days)} days · archive ${item.archive_enabled ? "on" : "off"}</small></div><span class="${badge(item.auto_delete_enabled ? "warning" : "available")}">${item.auto_delete_enabled ? "Auto delete" : "Protected"}</span></div>`).join("")
        : `<div class="operations-empty">No retention policies configured.</div>`;
    } else retentionBox.textContent = "Unable to load retention policies.";
  }

  async function loadSettings() {
    const [user, system] = await Promise.all([settled(api.userSettings()), settled(api.systemSettings())]);
    const userBox = el("userSettingsList");
    if (user.ok) {
      const items = user.value.items || [];
      userBox.innerHTML = items.length
        ? items.map((item) => `<div class="operations-row"><strong>${esc(item.key)}</strong><small>${esc(item.value_json)}</small></div>`).join("")
        : `<div class="operations-empty">No user settings saved.</div>`;
    } else userBox.textContent = "Unable to load user settings.";

    const systemBox = el("systemSettingsList");
    if (system.ok) {
      const items = system.value.items || [];
      systemBox.innerHTML = items.length
        ? items.map((item) => `<div class="operations-row"><div><strong>${esc(item.key)}</strong><small>${esc(item.category)} · ${esc(item.description || "No description")}</small></div><small>${esc(item.value_json)}</small></div>`).join("")
        : `<div class="operations-empty">No system settings configured.</div>`;
    } else systemBox.textContent = "Unable to load system settings.";
  }

  async function loadIot() {
    const [broker, messages] = await Promise.all([settled(api.iotBroker()), settled(api.iotMessages())]);
    const brokerBox = el("iotBrokerStatus");
    if (broker.ok) {
      if (broker.value.status) {
        brokerBox.innerHTML = kpi("Broker", broker.value.status, broker.value.mqtt_integrated ? "MQTT integrated" : "MQTT not integrated");
      } else {
        brokerBox.innerHTML = (broker.value.items || []).map((item) => kpi(item.broker_name, item.status, item.host ? `${item.host}:${item.port}` : "No broker host")).join("");
      }
    } else brokerBox.textContent = "Unable to load broker status.";

    const messageBox = el("iotMessages");
    if (messages.ok) {
      const items = messages.value.items || [];
      messageBox.innerHTML = items.length
        ? items.map((item) => `<div class="operations-row"><div><strong>${esc(item.topic)}</strong><small>${esc(item.protocol)} · ${esc(item.direction)} · ${esc(time(item.received_at))}</small></div><span class="${badge(item.status)}">${esc(item.status)}</span></div>`).join("")
        : `<div class="operations-empty">No IoT messages recorded.</div>`;
    } else messageBox.textContent = "Unable to load IoT messages.";
  }

  async function loadIntegration() {
    const result = await settled(api.integrationStatus());
    const box = el("integrationStatus");
    if (!result.ok) {
      box.textContent = "Unable to load integration status.";
      return;
    }
    box.innerHTML = Object.entries(result.value.checks || {})
      .map(([name, status]) => kpi(name.toUpper(), status, "M18"))
      .join("");
  }

  async function loadAi() {
    const [inferences, advisories] = await Promise.all([settled(api.aiInferences()), settled(api.aiAdvisories())]);
    const inferenceBox = el("aiInferences");
    if (inferences.ok) {
      const items = inferences.value.items || [];
      inferenceBox.innerHTML = items.length
        ? items.map((item) => `<div class="operations-row"><div><strong>${esc(item.prediction_label || item.task_type)}</strong><small>${esc(item.task_type)} · confidence ${esc(item.confidence)} · ${esc(time(item.created_at))}</small></div><span class="${badge(item.status)}">${esc(item.status)}</span></div>`).join("")
        : `<div class="operations-empty">No AI inferences recorded.</div>`;
    } else inferenceBox.textContent = "Unable to load AI inferences.";

    const advisoryBox = el("aiAdvisories");
    if (advisories.ok) {
      const items = advisories.value.items || [];
      advisoryBox.innerHTML = items.length
        ? items.map((item) => `<div class="operations-row"><div><strong>${esc(item.title)}</strong><small>${esc(item.category)} · ${esc(item.recommendation_text)}</small></div><span class="${badge(item.status)}">${esc(item.status)}</span></div>`).join("")
        : `<div class="operations-empty">No advisories recorded.</div>`;
    } else advisoryBox.textContent = "Unable to load advisories.";
  }

  async function refreshActiveTab() {
    clearMessage();
    if (!active) return;
    const loaders = {
      overview: loadOverview,
      irrigation: loadIrrigation,
      water: loadWater,
      power: loadPower,
      alerts: loadAlerts,
      reports: loadReports,
      analytics: loadAnalytics,
      settings: loadSettings,
      iot: loadIot,
      integration: loadIntegration,
      ai: loadAi,
    };
    await loaders[activeTab]?.();
  }

  function bindForm(formId, submitter) {
    const form = el(formId);
    if (!form) return;
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      try {
        await submitter(new FormData(form));
        showMessage("Saved successfully.");
      } catch (error) {
        showMessage(error.message || "Operation failed.", "error");
      }
    });
  }

  function init() {
    if (initialized) return;
    initialized = true;
    document.querySelectorAll("[data-module-tab]").forEach((button) => {
      button.addEventListener("click", () => {
        activeTab = button.dataset.moduleTab;
        document.querySelectorAll("[data-module-tab]").forEach((item) => item.classList.toggle("active", item === button));
        document.querySelectorAll("[data-module-panel]").forEach((panel) => panel.classList.toggle("active", panel.dataset.modulePanel === activeTab));
        refreshActiveTab();
      });
    });

    el("operationsRefresh")?.addEventListener("click", () => {
      refreshActiveTab();
      if (activeTab === "overview") populateDeviceSelects();
    });

    el("irrigationDeviceSelect")?.addEventListener("change", loadIrrigation);
    el("waterDeviceSelect")?.addEventListener("change", loadWater);
    el("powerDeviceSelect")?.addEventListener("change", loadPower);

    bindForm("irrigationCommandForm", async () => {
      const deviceId = el("irrigationDeviceSelect").value;
      if (!deviceId) throw new Error("Select a device.");
      await api.createIrrigationEvent(deviceId, {
        action: el("irrigationAction").value,
        mode: el("irrigationMode").value,
        duration_seconds: Number(el("irrigationDuration").value),
      });
      await loadIrrigation();
    });

    bindForm("irrigationScheduleForm", async () => {
      const deviceId = el("irrigationScheduleDeviceSelect").value;
      if (!deviceId) throw new Error("Select a device.");
      await api.createIrrigationSchedule(deviceId, {
        name: el("irrigationScheduleName").value,
        start_time_utc: el("irrigationScheduleTime").value,
        days_of_week: el("irrigationScheduleDays").value,
        duration_seconds: Number(el("irrigationScheduleDuration").value),
      });
      await loadIrrigation();
    });

    bindForm("waterReadingForm", async () => {
      const deviceId = el("waterDeviceSelect").value;
      if (!deviceId) throw new Error("Select a device.");
      const now = new Date().toISOString();
      await api.ingestTankReading(deviceId, {
        message_id: `tank-${Date.now()}`,
        recorded_at: now,
        tank_level_percent: Number(el("waterTankLevel").value),
        water_liters: el("waterLiters").value ? Number(el("waterLiters").value) : null,
        tank_capacity_liters: el("waterCapacity").value ? Number(el("waterCapacity").value) : null,
      });
      await api.ingestFlowReading(deviceId, {
        message_id: `flow-${Date.now()}`,
        recorded_at: now,
        flow_rate_lpm: Number(el("waterFlow").value),
        total_liters: null,
      });
      await loadWater();
    });

    bindForm("powerReadingForm", async () => {
      const deviceId = el("powerDeviceSelect").value;
      if (!deviceId) throw new Error("Select a device.");
      await api.ingestPowerReading(deviceId, {
        message_id: `power-${Date.now()}`,
        recorded_at: new Date().toISOString(),
        battery_percent: el("batteryPercent").value ? Number(el("batteryPercent").value) : null,
        battery_voltage: el("batteryVoltage").value ? Number(el("batteryVoltage").value) : null,
        solar_voltage: el("solarVoltage").value ? Number(el("solarVoltage").value) : null,
        solar_charging: el("solarCharging").value === "true",
      });
      await loadPower();
    });

    bindForm("alertCreateForm", async () => {
      await api.createAlert({
        module: el("alertModule").value,
        severity: el("alertSeverity").value,
        category: el("alertCategory").value,
        message: el("alertMessage").value,
      });
      await Promise.all([loadAlerts(), loadOverview()]);
    });

    bindForm("alertRuleForm", async () => {
      await api.createAlertRule({
        name: el("alertRuleName").value,
        module: el("alertRuleModule").value,
        metric: el("alertRuleMetric").value,
        operator: el("alertRuleOperator").value,
        threshold_value: Number(el("alertRuleThreshold").value),
        severity: el("alertRuleSeverity").value,
        cooldown_seconds: 300,
        enabled: true,
      });
      await loadAlerts();
    });

    bindForm("reportCreateForm", async () => {
      let filter = {};
      try {
        filter = JSON.parse(el("reportFilter").value || "{}");
      } catch (_error) {
        throw new Error("Report filter must be valid JSON.");
      }
      await api.createReport({
        report_type: el("reportType").value,
        format: el("reportFormat").value,
        filter,
      });
      await Promise.all([loadReports(), loadOverview()]);
    });

    bindForm("userSettingForm", async () => {
      await api.updateUserSetting(el("userSettingKey").value, {
        value: Number.isNaN(Number(el("userSettingValue").value)) ? el("userSettingValue").value : Number(el("userSettingValue").value),
        category: "user",
      });
      await loadSettings();
    });

    bindForm("aiInferenceForm", async () => {
      await api.createAiInference({
        task_type: el("aiTask").value,
        confidence: Number(el("aiConfidence").value),
        prediction_label: el("aiPrediction").value,
        risk_level: el("aiRisk").value,
        result: { source: "built-in-rule-engine", prediction_label: el("aiPrediction").value },
      });
      await loadAi();
    });

    bindForm("aiAdvisoryForm", async () => {
      await api.createAiAdvisory({
        category: el("aiAdvisoryCategory").value,
        title: el("aiAdvisoryTitle").value,
        recommendation_text: el("aiAdvisoryRecommendation").value,
        safety_notice: el("aiAdvisorySafety").value || null,
      });
      await loadAi();
    });

    el("rebuildAnalyticsBtn")?.addEventListener("click", async () => {
      try {
        const result = await api.rebuildAnalytics();
        showMessage(`Analytics rebuilt: ${result.created} new hourly aggregate(s).`);
        await loadAnalytics();
      } catch (error) {
        showMessage(error.message || "Unable to rebuild analytics.", "error");
      }
    });

    el("integrationTestBtn")?.addEventListener("click", async () => {
      try {
        const result = await api.integrationSelfTest();
        el("integrationTestResult").innerHTML = kpi("Self-test", result.passed ? "Passed" : "Failed", time(result.generated_at));
        showMessage("Integration self-test completed.");
      } catch (error) {
        showMessage(error.message || "Self-test failed.", "error");
      }
    });
  }

  window.FarmOperationsApp = {
    open() {
      active = true;
      init();
      populateDeviceSelects().then(() => refreshActiveTab());
      if (pollHandle) clearInterval(pollHandle);
      pollHandle = setInterval(refreshActiveTab, 15000);
    },
    close() {
      active = false;
      if (pollHandle) {
        clearInterval(pollHandle);
        pollHandle = null;
      }
    },
  };
})();
