import { useState, type FormEvent } from "react";
import { api } from "../api";
import type { GenericRecord } from "../types";
import { asArray, fmtAgo, fmtTime, pretty } from "../utils";
import { ModuleShell } from "../components/ModuleShell";
import { useModuleData } from "../components/hooks";
import { Badge, Card, EmptyState, SelectField, TextField } from "../components/ui";
import { ALERT_MODULE_OPTIONS, featureLabel } from "../featureNames";

export function FM13_Alerts() {
  const m = useModuleData({
    alerts: () => api.alerts(100),
    rules: () => api.alertRules(),
    notifications: () => api.notifications(),
  });
  const [module, setModule] = useState("M17");
  const [category, setCategory] = useState("safety");
  const [severity, setSeverity] = useState("warning");
  const [message, setMessage] = useState("");
  const [ruleName, setRuleName] = useState("");
  const [metric, setMetric] = useState("soil_moisture_percent");
  const [operator, setOperator] = useState("<");
  const [threshold, setThreshold] = useState("20");

  const alerts = asArray(m.data.alerts as GenericRecord[]);
  const rules = asArray(m.data.rules as GenericRecord[]);
  const notifications = asArray(m.data.notifications as GenericRecord[]);

  return (
    <ModuleShell title="Alerts & Notifications"
      description="Threshold rules, active alerts, and notifications from live farm records."
      loading={m.loading} success={m.notice} errors={m.errors} onRefresh={() => void m.refresh()}>
      <div className="ops-grid">
        <div className="detail-stack">
          <Card title="Alerts" subtitle={`${alerts.length} records`}>
            {!alerts.length ? <EmptyState icon="bell" title="No alerts" message="Alerts raised by modules or threshold rules appear here." /> :
              <div className="entity-list">{alerts.map((a, i) => (
                <div key={i} className="entity-row">
                  <div><b>{String(a.message ?? "Alert")}</b> <Badge value={a.severity ? String(a.severity) : null} /> <Badge value={a.status ? String(a.status) : null} />
                    <div className="muted small">{featureLabel(String(a.module ?? ""))} · {pretty(String(a.category ?? ""))} · {fmtTime(String(a.created_at ?? ""))}</div>
                  </div>
                  {!["cleared", "acknowledged"].includes(String(a.status)) && <button type="button" className="btn ghost small" onClick={async () => {
                    try { await m.run(() => api.updateAlert(String(a.alert_id ?? a.id), "cleared"), "Alert cleared."); }
                    catch (err) { m.showError(err); }
                  }}>Resolve</button>}
                </div>
              ))}</div>}
            <form className="form-stack subform" onSubmit={async (e: FormEvent) => {
              e.preventDefault();
              try { await m.run(() => api.createAlert({ module, category, severity, message }), "Alert created."); setMessage(""); }
              catch (err) { m.showError(err); }
            }}>
              <h4 className="subhead">Raise alert</h4>
              <div className="form-row">
                <SelectField label="Source area" value={module} onChange={setModule} options={ALERT_MODULE_OPTIONS} />
                <TextField label="Category" value={category} onChange={setCategory} required />
                <SelectField label="Severity" value={severity} onChange={setSeverity}
                  options={["info", "warning", "critical"].map((v) => ({ value: v, label: v }))} />
              </div>
              <TextField label="Message" value={message} onChange={setMessage} required />
              <button type="submit" className="btn primary small">Create alert</button>
            </form>
          </Card>
        </div>
        <div className="detail-stack">
          <Card title="Alert rules" subtitle={`${rules.length} configured`}>
            {!rules.length ? <EmptyState icon="settings" title="No rules" message="Threshold rules evaluate incoming telemetry." /> :
              <div className="entity-list">{rules.map((r, i) => (
                <div key={i} className="entity-row">
                  <div><b>{String(r.name)}</b> <Badge value={r.enabled ? "active" : "inactive"} />
                    <div className="muted small">{String(r.metric ?? "")} {String(r.operator ?? "")} {String(r.threshold_value ?? "")} · {pretty(String(r.severity ?? ""))}</div>
                  </div>
                  <button type="button" className="btn ghost small" onClick={async () => {
                    try { await m.run(() => api.deleteAlertRule(String(r.rule_id ?? r.id)), "Rule deleted."); }
                    catch (err) { m.showError(err); }
                  }}>Delete</button>
                </div>
              ))}</div>}
            <form className="form-stack subform" onSubmit={async (e: FormEvent) => {
              e.preventDefault();
              try {
                await m.run(() => api.createAlertRule({
                  name: ruleName, module, metric, operator, threshold_value: Number(threshold), severity,
                }), "Alert rule created.");
                setRuleName("");
              } catch (err) { m.showError(err); }
            }}>
              <h4 className="subhead">Add threshold rule</h4>
              <TextField label="Rule name" value={ruleName} onChange={setRuleName} required />
              <div className="form-row">
                <TextField label="Metric" value={metric} onChange={setMetric} required />
                <SelectField label="Operator" value={operator} onChange={setOperator}
                  options={["<", "<=", ">", ">=", "==", "!="].map((v) => ({ value: v, label: v }))} />
                <TextField label="Threshold" type="number" step="any" value={threshold} onChange={setThreshold} required />
              </div>
              <button type="submit" className="btn ghost small">Create rule</button>
            </form>
          </Card>
          <Card title="Notifications" subtitle={`${notifications.length} total`}>
            {!notifications.length ? <EmptyState icon="report" title="No notifications" message="System notifications appear here." /> :
              <div className="entity-list">{notifications.map((n, i) => (
                <div key={i} className="entity-row">
                  <div><b>{String(n.title ?? n.message ?? "Notification")}</b>
                    <div className="muted small">{fmtAgo(String(n.created_at ?? ""))}</div>
                  </div>
                  {!n.read_at && <button type="button" className="btn ghost small" onClick={async () => {
                    try { await m.run(() => api.markNotificationRead(String(n.notification_id ?? n.id)), "Marked read."); }
                    catch (err) { m.showError(err); }
                  }}>Mark read</button>}
                </div>
              ))}</div>}
          </Card>
        </div>
      </div>
    </ModuleShell>
  );
}
