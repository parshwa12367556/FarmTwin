import { useCallback, useEffect, useState } from "react";
import { api } from "../api";
import type { GenericRecord, UserProfile } from "../types";
import { asArray, downloadBlob, fmtAgo, fmtTime, fmtVal, pretty } from "../utils";
import { Badge, Card, EmptyState, ErrorBanner, JsonTable, Loading, SelectField, StatusMessage, TextField } from "./ui";
import { ALERT_MODULE_OPTIONS, featureLabel } from "../featureNames";
import { permissionLabel } from "../permissionLabels";

type OpTab = "alerts" | "resources" | "reports" | "integration" | "settings" | "account";

interface Props {
  user: UserProfile;
  onUserUpdate: (u: UserProfile) => void;
}

export function OperationsView({ user, onUserUpdate }: Props) {
  const [tab, setTab] = useState<OpTab>("alerts");
  const [data, setData] = useState<Record<string, unknown>>({});
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    const calls: Record<string, () => Promise<unknown>> = {
      alerts: () => api.alerts(100),
      rules: () => api.alertRules(),
      notifications: () => api.notifications(),
      faults: () => api.faults(),
      reports: () => api.reports(),
      aggregates: () => api.analyticsAggregates(),
      retention: () => api.retentionPolicies(),
      integration: () => api.integrationStatus(),
      broker: () => api.iotBroker(),
      messages: () => api.iotMessages(50),
      sysSettings: () => api.systemSettings(),
      userSettings: () => api.userSettings(),
      models: () => api.aiModels(),
      inferences: () => api.aiInferences(),
      advisories: () => api.aiAdvisories(),
      devices: () => api.devices(100),
      sessions: () => api.sessions(),
    };
    const entries = Object.entries(calls);
    const results = await Promise.allSettled(entries.map(([, fn]) => fn()));
    const next: Record<string, unknown> = {};
    results.forEach((r, i) => { if (r.status === "fulfilled") next[entries[i][0]] = r.value; });
    setData(next);
    setLoading(false);
  }, []);

  useEffect(() => { void load(); }, [load]);

  async function run(fn: () => Promise<unknown>, success: string) {
    setError(""); setNotice("");
    try {
      const res = await fn();
      setNotice(success);
      await load();
      return res;
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed");
      return null;
    }
  }

  const devices = asArray(data.devices as GenericRecord[]);

  return (
    <div className="operations-view">
      <div className="page-head">
        <div>
          <h1>Operations Console</h1>
          <p className="muted">Authorized farm, robot, irrigation, water, power, and safety workflows backed by live endpoints.</p>
        </div>
        <div className="head-controls">
          <button type="button" className="btn ghost" onClick={() => void load()}>Refresh all</button>
        </div>
      </div>

      <div className="tabs">
        {([
          ["alerts", "Alerts & safety"], ["resources", "Irrigation / water / power"],
          ["reports", "Reports & analytics"], ["integration", "Integration & IoT"],
          ["settings", "Settings & AI"], ["account", "Account & security"],
        ] as Array<[OpTab, string]>).map(([k, label]) => (
          <button key={k} type="button" className={tab === k ? "active" : ""} onClick={() => { setTab(k); setNotice(""); setError(""); }}>{label}</button>
        ))}
      </div>

      <ErrorBanner message={error} />
      <StatusMessage kind="success" text={notice} />
      {loading && <Loading label="Loading operational data…" />}

      {tab === "alerts" && <AlertsTab data={data} run={run} />}
      {tab === "resources" && <ResourcesTab devices={devices} run={run} />}
      {tab === "reports" && <ReportsTab data={data} run={run} />}
      {tab === "integration" && <IntegrationTab data={data} run={run} />}
      {tab === "settings" && <SettingsTab data={data} run={run} />}
      {tab === "account" && <AccountTab user={user} data={data} run={run} onUserUpdate={onUserUpdate} />}
    </div>
  );
}

type RunFn = (fn: () => Promise<unknown>, success: string) => Promise<unknown>;

function AlertsTab({ data, run }: { data: Record<string, unknown>; run: RunFn }) {
  const [module, setModule] = useState("M17");
  const [category, setCategory] = useState("safety");
  const [severity, setSeverity] = useState("medium");
  const [message, setMessage] = useState("");
  const [faultType, setFaultType] = useState("sensor");
  const [faultSeverity, setFaultSeverity] = useState("medium");
  const [description, setDescription] = useState("");
  const [ruleName, setRuleName] = useState("");
  const [metric, setMetric] = useState("soil_moisture_percent");
  const [op, setOp] = useState("lt");
  const [threshold, setThreshold] = useState("20");

  const alerts = asArray(data.alerts as GenericRecord[]);
  const rules = asArray(data.rules as GenericRecord[]);
  const notifications = asArray(data.notifications as GenericRecord[]);
  const faults = asArray(data.faults as GenericRecord[]);

  return (
    <div className="ops-grid">
      <Card title="Active & historical alerts" subtitle={`${alerts.length} records`}>
        {alerts.length === 0 ? <EmptyState icon="bell" title="No alerts" message="Alerts raised by modules will appear here." /> :
          <div className="entity-list">{alerts.map((a, i) => (
            <div key={i} className="entity-row">
              <div><b>{String(a.message ?? a.id ?? "Alert")}</b> <Badge value={String(a.severity ?? "")} />
                <div className="muted small">{featureLabel(String(a.module ?? ""))} · {pretty(String(a.category ?? ""))} · {fmtTime(String(a.created_at ?? ""))} · {pretty(String(a.status ?? ""))}</div>
              </div>
              {String(a.status ?? "") !== "resolved" && (
                <button type="button" className="btn ghost small" onClick={() => void run(() => api.updateAlert(String(a.alert_id ?? a.id), "resolved"), "Alert resolved.")}>Resolve</button>
              )}
            </div>
          ))}</div>}
        <form className="form-stack subform" onSubmit={async (e) => {
          e.preventDefault();
          const res = await run(() => api.createAlert({ module, category, severity, message }), "Alert created.");
          if (res) setMessage("");
        }}>
          <h4 className="subhead">Raise alert</h4>
          <div className="form-row">
            <SelectField label="Source area" value={module} onChange={setModule} options={ALERT_MODULE_OPTIONS} />
            <TextField label="Category" value={category} onChange={setCategory} required />
            <SelectField label="Severity" value={severity} onChange={setSeverity}
              options={["low", "medium", "high", "critical"].map((v) => ({ value: v, label: v }))} />
          </div>
          <TextField label="Message" value={message} onChange={setMessage} required />
          <button type="submit" className="btn primary small">Create alert</button>
        </form>
      </Card>

      <div className="detail-stack">
        <Card title="Safety faults" subtitle={`${faults.length} records`}>
          {faults.length === 0 ? <EmptyState icon="alert" title="No faults" message="No safety faults have been reported." /> :
            <div className="entity-list">{faults.map((f, i) => (
              <div key={i} className="entity-row">
                <div><b>{String(f.fault_type ?? "Fault")}</b> <Badge value={String(f.severity ?? "")} />
                  <div className="muted small">{String(f.description ?? "")} · {fmtTime(String(f.created_at ?? ""))}</div>
                </div>
                {!f.resolved_at && (
                  <button type="button" className="btn ghost small" onClick={() => {
                    const note = window.prompt("Resolution note", "Inspected and resolved");
                    if (note !== null) void run(() => api.resolveFault(String(f.fault_id ?? f.id), note), "Fault resolved.");
                  }}>Resolve</button>
                )}
              </div>
            ))}</div>}
          <form className="form-stack subform" onSubmit={async (e) => {
            e.preventDefault();
            const res = await run(() => api.createFault({ fault_type: faultType, severity: faultSeverity, description }), "Fault recorded.");
            if (res) setDescription("");
          }}>
            <h4 className="subhead">Report fault</h4>
            <div className="form-row">
              <TextField label="Fault type" value={faultType} onChange={setFaultType} required />
              <SelectField label="Severity" value={faultSeverity} onChange={setFaultSeverity}
                options={["low", "medium", "high", "critical"].map((v) => ({ value: v, label: v }))} />
            </div>
            <TextField label="Description" value={description} onChange={setDescription} required />
            <button type="submit" className="btn primary small">Report fault</button>
          </form>
        </Card>

        <Card title="Alert rules" subtitle={`${rules.length} configured`}>
          {rules.length === 0 ? <EmptyState icon="settings" title="No rules" message="Threshold rules evaluate incoming telemetry." /> :
            <div className="entity-list">{rules.map((r, i) => (
              <div key={i} className="entity-row">
                <div><b>{String(r.name ?? "Rule")}</b> <Badge value={r.enabled ? "active" : "inactive"} />
                  <div className="muted small">{String(r.metric ?? "")} {String(r.operator ?? "")} {fmtVal(r.threshold_value)} · {pretty(String(r.severity ?? ""))}</div>
                </div>
                <button type="button" className="btn ghost small" onClick={() => void run(() => api.deleteAlertRule(String(r.rule_id ?? r.id)), "Rule deleted.")}>Delete</button>
              </div>
            ))}</div>}
          <form className="form-stack subform" onSubmit={async (e) => {
            e.preventDefault();
            const res = await run(() => api.createAlertRule({
              name: ruleName, module, metric, operator: op, threshold_value: Number(threshold), severity,
            }), "Alert rule created.");
            if (res) setRuleName("");
          }}>
            <h4 className="subhead">Add rule</h4>
            <TextField label="Rule name" value={ruleName} onChange={setRuleName} required />
            <div className="form-row">
              <TextField label="Metric" value={metric} onChange={setMetric} required />
              <SelectField label="Operator" value={op} onChange={setOp}
                options={["lt", "lte", "gt", "gte", "eq"].map((v) => ({ value: v, label: v }))} />
              <TextField label="Threshold" type="number" step="any" value={threshold} onChange={setThreshold} required />
            </div>
            <button type="submit" className="btn primary small">Create rule</button>
          </form>
        </Card>

        <Card title="Notifications" subtitle={`${notifications.length} total`}>
          {notifications.length === 0 ? <EmptyState icon="report" title="No notifications" message="System notifications appear here." /> :
            <div className="entity-list">{notifications.map((n, i) => (
              <div key={i} className="entity-row">
                <div><b>{String(n.title ?? n.message ?? "Notification")}</b>
                  <div className="muted small">{fmtAgo(String(n.created_at ?? ""))}</div>
                </div>
                {!n.read_at && <button type="button" className="btn ghost small" onClick={() => void run(() => api.markNotificationRead(String(n.notification_id ?? n.id)), "Marked read.")}>Mark read</button>}
              </div>
            ))}</div>}
        </Card>
      </div>
    </div>
  );
}

function ResourcesTab({ devices, run }: { devices: GenericRecord[]; run: RunFn }) {
  const [deviceId, setDeviceId] = useState("");
  const [events, setEvents] = useState<GenericRecord[]>([]);
  const [schedules, setSchedules] = useState<GenericRecord[]>([]);
  const [water, setWater] = useState<GenericRecord | null>(null);
  const [power, setPower] = useState<GenericRecord | null>(null);
  const [err, setErr] = useState("");
  const [action, setAction] = useState("start");
  const [duration, setDuration] = useState("300");
  const [schedName, setSchedName] = useState("");
  const [startTime, setStartTime] = useState("06:00");

  const options = [{ value: "", label: "Select a device…" }, ...devices.map((d) => ({ value: String(d.device_id), label: `${d.name ?? d.device_id} (${d.device_id})` }))];

  async function inspect(id: string) {
    if (!id) return;
    setErr("");
    const [e, s, w, p] = await Promise.allSettled([
      api.irrigationEvents(id, 50), api.irrigationSchedules(id), api.waterLatest(id), api.powerLatest(id),
    ]);
    if (e.status === "fulfilled") setEvents(asArray(e.value));
    else setErr(e.reason instanceof Error ? e.reason.message : "Failed to load irrigation events");
    if (s.status === "fulfilled") setSchedules(asArray(s.value));
    if (w.status === "fulfilled") setWater(w.value);
    if (p.status === "fulfilled") setPower(p.value);
  }

  useEffect(() => { if (!deviceId && devices.length) setDeviceId(String(devices[0].device_id)); }, [devices, deviceId]);
  useEffect(() => { void inspect(deviceId); }, [deviceId]);

  return (
    <div className="ops-grid">
      <Card title="Irrigation, water &amp; power" subtitle="Device-scoped irrigation, water, and solar power workflows">
        <div className="form-stack">
          <SelectField label="Device" value={deviceId} onChange={setDeviceId} options={options} />
          <ErrorBanner message={err} />
          <div className="form-row">
            <SelectField label="Irrigation action" value={action} onChange={setAction}
              options={["start", "stop", "auto_start", "auto_stop"].map((v) => ({ value: v, label: v }))} />
            <TextField label="Duration (s)" type="number" min={1} max={3600} value={duration} onChange={setDuration} />
          </div>
          <button type="button" className="btn primary small" disabled={!deviceId} onClick={() => void run(
            () => api.createIrrigationEvent(deviceId, { action, mode: "manual", duration_seconds: action.includes("start") ? Number(duration) : null }),
            "Irrigation event recorded.",
          )}>Send irrigation event</button>

          <h4 className="subhead">Create schedule</h4>
          <div className="form-row">
            <TextField label="Schedule name" value={schedName} onChange={setSchedName} required />
            <TextField label="Start time (HH:MM UTC)" value={startTime} onChange={setStartTime} required hint="HH:MM" />
            <TextField label="Duration (s)" type="number" min={1} value={duration} onChange={setDuration} required />
          </div>
          <button type="button" className="btn ghost small" disabled={!deviceId || !schedName} onClick={async () => {
            const res = await run(() => api.createIrrigationSchedule(deviceId, {
              name: schedName, start_time_utc: startTime, duration_seconds: Number(duration),
            }), "Schedule created.");
            if (res) { setSchedName(""); void inspect(deviceId); }
          }}>Create schedule</button>
        </div>
      </Card>
      <div className="detail-stack">
        <Card title="Water & power latest">
          <h4 className="subhead">Water Management</h4>
          {water && (water.tank || water.flow) ? <JsonTable rows={[water.tank, water.flow].filter(Boolean) as GenericRecord[]} /> : <p className="muted small">No tank or flow reading yet.</p>}
          <h4 className="subhead">Solar &amp; Power Management</h4>
          {power?.reading ? <JsonTable rows={[power.reading as GenericRecord]} /> : <p className="muted small">No battery or solar reading yet.</p>}
        </Card>
        <Card title="Irrigation events" subtitle={`${events.length} records`}>
          <JsonTable rows={events} empty="No irrigation events for this device." />
        </Card>
        <Card title="Irrigation schedules" subtitle={`${schedules.length} configured`}>
          <JsonTable rows={schedules} empty="No irrigation schedules for this device." />
        </Card>
      </div>
    </div>
  );
}

function ReportsTab({ data, run }: { data: Record<string, unknown>; run: RunFn }) {
  const [reportType, setReportType] = useState("summary");
  const [format, setFormat] = useState("json");
  const reports = asArray(data.reports as GenericRecord[]);
  const aggregates = asArray(data.aggregates as GenericRecord[]);
  const retention = asArray(data.retention as GenericRecord[]);

  async function download(uid: string) {
    try {
      const blob = await api.downloadReport(uid);
      downloadBlob(blob, `farmtwin-report-${uid}.${format}`);
    } catch (err) {
      setErrorDownload(err instanceof Error ? err.message : "Download failed");
    }
  }
  const [errorDownload, setErrorDownload] = useState("");

  return (
    <div className="ops-grid">
      <Card title="Generate report" subtitle="CSV / JSON / PDF report export">
        <form className="form-stack" onSubmit={async (e) => {
          e.preventDefault();
          setErrorDownload("");
          await run(() => api.createReport({ report_type: reportType, format }), "Report queued/created.");
        }}>
          <div className="form-row">
            <TextField label="Report type" value={reportType} onChange={setReportType} required />
            <SelectField label="Format" value={format} onChange={setFormat}
              options={["json", "csv", "pdf"].map((v) => ({ value: v, label: v }))} />
          </div>
          <button type="submit" className="btn primary">Generate report</button>
        </form>
        <ErrorBanner message={errorDownload} />
      </Card>
      <div className="detail-stack">
        <Card title="Reports" subtitle={`${reports.length} generated`}>
          {reports.length === 0 ? <EmptyState icon="report" title="No reports" message="Generate a report to see downloadable artifacts." /> :
            <div className="entity-list">{reports.map((r, i) => (
              <div key={i} className="entity-row">
                <div><b>{String(r.report_type ?? "Report")}</b> <Badge value={String(r.status ?? "")} />
                  <div className="muted small">{String(r.format ?? "")} · {fmtTime(String(r.created_at ?? ""))}</div>
                </div>
                {r.report_uid ? <button type="button" className="btn ghost small" onClick={() => void download(String(r.report_uid))}>Download</button> : null}
              </div>
            ))}</div>}
        </Card>
        <Card title="Analytics aggregates" subtitle="Computed farm metrics"
          actions={<button type="button" className="btn ghost small" onClick={() => void run(() => api.rebuildAnalytics(), "Aggregates rebuilt.")}>Rebuild</button>}>
          <JsonTable rows={aggregates} empty="No aggregates computed yet." />
        </Card>
        <Card title="Retention policies" subtitle="Data retention configuration">
          <JsonTable rows={retention} />
        </Card>
      </div>
    </div>
  );
}

function IntegrationTab({ data, run }: { data: Record<string, unknown>; run: RunFn }) {
  const checks = (data.integration as { checks?: Record<string, unknown> } | undefined)?.checks ?? {};
  return (
    <div className="ops-grid">
      <Card title="System health checks" subtitle="Live service status"
        actions={<button type="button" className="btn ghost small" onClick={() => void run(() => api.integrationSelfTest(), "Self-test completed.")}>Run self-test</button>}>
        <div className="kv-compact">
          {Object.entries(checks).map(([k, v]) => (
            <div key={k}><span className="muted">{pretty(k)}</span><Badge value={typeof v === "string" ? v : JSON.stringify(v)} /></div>
          ))}
        </div>
      </Card>
      <div className="detail-stack">
        <Card title="Device connectivity" subtitle="MQTT broker integration is deferred; live updates use the built-in event stream">
          <JsonTable rows={asArray((data.broker as { items?: GenericRecord[] } | undefined)?.items)} />
        </Card>
        <Card title="IoT messages" subtitle={`${asArray(data.messages as GenericRecord[]).length} recorded`}>
          <JsonTable rows={asArray(data.messages as GenericRecord[])} empty="No IoT messages ingested." />
        </Card>
      </div>
    </div>
  );
}

function SettingsTab({ data, run }: { data: Record<string, unknown>; run: RunFn }) {
  const [modelName, setModelName] = useState("");
  const [taskType, setTaskType] = useState("advisory");
  const [confidence, setConfidence] = useState("0.8");
  const [advCategory, setAdvCategory] = useState("irrigation");
  const [advTitle, setAdvTitle] = useState("");
  const [advText, setAdvText] = useState("");
  const [sysKey, setSysKey] = useState("");
  const [sysValue, setSysValue] = useState("");

  const sysSettings = asArray((data.sysSettings as { items?: GenericRecord[] } | undefined)?.items);
  const userSettings = asArray((data.userSettings as { items?: GenericRecord[] } | undefined)?.items);
  const models = asArray(data.models as GenericRecord[]);
  const inferences = asArray(data.inferences as GenericRecord[]);
  const advisories = asArray(data.advisories as GenericRecord[]);

  return (
    <div className="ops-grid">
      <div className="detail-stack">
        <Card title="System settings" subtitle="Read-only view of system configuration">
          <JsonTable rows={sysSettings} />
          <form className="form-inline subform" onSubmit={(e) => {
            e.preventDefault();
            void run(() => api.updateSystemSetting(sysKey, { value: sysValue }), "System setting updated.");
          }}>
            <TextField label="Key" value={sysKey} onChange={setSysKey} required />
            <TextField label="Value" value={sysValue} onChange={setSysValue} required />
            <button type="submit" className="btn ghost small">Update</button>
          </form>
        </Card>
        <Card title="User settings" subtitle={`${userSettings.length} preferences`}>
          <JsonTable rows={userSettings} empty="No user preferences saved." />
        </Card>
      </div>
      <div className="detail-stack">
        <Card title="AI models, inferences &amp; advisories" subtitle="Crop disease, pest, nutrient, and advisory outputs">
          <h4 className="subhead">Models ({models.length})</h4>
          <JsonTable rows={models} empty="No AI models registered." />
          <h4 className="subhead">Inferences ({inferences.length})</h4>
          <form className="form-stack subform" onSubmit={async (e) => {
            e.preventDefault();
            const res = await run(() => api.createAiInference({ task_type: taskType, model_name: modelName || undefined, confidence: Number(confidence) }), "Inference recorded.");
            if (res) setModelName("");
          }}>
            <div className="form-row">
              <TextField label="Task type" value={taskType} onChange={setTaskType} required />
              <TextField label="Model name" value={modelName} onChange={setModelName} />
              <TextField label="Confidence" type="number" step="any" min={0} max={1} value={confidence} onChange={setConfidence} required />
            </div>
            <button type="submit" className="btn ghost small">Record inference</button>
          </form>
          <JsonTable rows={inferences} empty="No inferences recorded." />
          <h4 className="subhead">Advisories ({advisories.length})</h4>
          <form className="form-stack subform" onSubmit={async (e) => {
            e.preventDefault();
            const res = await run(() => api.createAiAdvisory({ category: advCategory, title: advTitle, recommendation_text: advText }), "Advisory created.");
            if (res) { setAdvTitle(""); setAdvText(""); }
          }}>
            <div className="form-row">
              <TextField label="Category" value={advCategory} onChange={setAdvCategory} required />
              <TextField label="Title" value={advTitle} onChange={setAdvTitle} required />
            </div>
            <TextField label="Recommendation" value={advText} onChange={setAdvText} required />
            <button type="submit" className="btn ghost small">Create advisory</button>
          </form>
          <JsonTable rows={advisories} empty="No advisories generated." />
        </Card>
      </div>
    </div>
  );
}

function AccountTab({ user, data, run, onUserUpdate }: { user: UserProfile; data: Record<string, unknown>; run: RunFn; onUserUpdate: (u: UserProfile) => void }) {
  const [curPw, setCurPw] = useState("");
  const [newPw, setNewPw] = useState("");
  const [enroll, setEnroll] = useState<GenericRecord | null>(null);
  const [mfaCode, setMfaCode] = useState("");
  const sessions = asArray(data.sessions as GenericRecord[]);

  return (
    <div className="ops-grid">
      <Card title="Profile &amp; password" subtitle="Account security settings">
        <div className="kv-compact">
          <div><span className="muted">Username</span><b>{user.username}</b></div>
          <div><span className="muted">Role</span><Badge value={user.role} /></div>
          <div><span className="muted">Status</span><Badge value={user.status} /></div>
          <div><span className="muted">MFA</span><Badge value={user.mfa_enabled ? "active" : "inactive"} /></div>
          <div><span className="muted">Permissions</span><b>{user.permissions.length} granted</b></div>
        </div>
        <p className="small muted">Access: {user.permissions.map((p) => permissionLabel(p)).join(" · ") || "none"}</p>
        <form className="form-stack subform" onSubmit={async (e) => {
          e.preventDefault();
          const res = await run(() => api.changePassword(curPw, newPw), "Password changed.");
          if (res) { setCurPw(""); setNewPw(""); }
        }}>
          <h4 className="subhead">Change password</h4>
          <TextField label="Current password" type="password" value={curPw} onChange={setCurPw} required autoComplete="current-password" />
          <TextField label="New password" type="password" value={newPw} onChange={setNewPw} required autoComplete="new-password" />
          <button type="submit" className="btn primary small">Change password</button>
        </form>
      </Card>
      <div className="detail-stack">
        <Card title="MFA" subtitle="TOTP enrollment & verification">
          {!user.mfa_enabled && !enroll && (
            <button type="button" className="btn ghost" onClick={async () => {
              try { setEnroll(await api.mfaEnroll()); } catch (err) { alert(err instanceof Error ? err.message : "Enrollment failed"); }
            }}>Enroll authenticator</button>
          )}
          {enroll && (
            <div className="secret-box">
              <b>Add this secret to your authenticator app</b>
              <code>{String(enroll.secret ?? "")}</code>
              <p className="small muted">{String(enroll.otpauth_uri ?? "")}</p>
              <TextField label="Verification code" value={mfaCode} onChange={setMfaCode} required inputMode="numeric" />
              <button type="button" className="btn primary small" onClick={async () => {
                try {
                  await api.mfaVerify(mfaCode);
                  setEnroll(null); setMfaCode("");
                  onUserUpdate({ ...user, mfa_enabled: true });
                  await run(async () => ({}), "MFA enabled.");
                } catch (err) { alert(err instanceof Error ? err.message : "Verification failed"); }
              }}>Enable MFA</button>
            </div>
          )}
          {user.mfa_enabled && (
            <form className="form-stack" onSubmit={async (e) => {
              e.preventDefault();
              await run(() => api.mfaDisable(curPw, mfaCode), "MFA disabled.");
              onUserUpdate({ ...user, mfa_enabled: false });
            }}>
              <TextField label="Current password" type="password" value={curPw} onChange={setCurPw} required autoComplete="current-password" />
              <TextField label="Authenticator code" value={mfaCode} onChange={setMfaCode} required inputMode="numeric" />
              <button type="submit" className="btn danger small">Disable MFA</button>
            </form>
          )}
        </Card>
        <Card title="Active sessions" subtitle={`${sessions.length} sessions`}>
          <JsonTable rows={sessions} empty="No active sessions." />
        </Card>
      </div>
    </div>
  );
}
