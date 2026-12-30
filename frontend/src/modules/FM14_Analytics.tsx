import { useEffect, useState } from "react";
import { api } from "../api";
import type { GenericRecord } from "../types";
import { asArray } from "../utils";
import { ModuleShell } from "../components/ModuleShell";
import { useModuleData } from "../components/hooks";
import { LineChart } from "../components/Chart";
import { Card, EmptyState, JsonTable, SelectField, TextField } from "../components/ui";

export function FM14_Analytics() {
  const m = useModuleData({
    aggregates: () => api.analyticsAggregates(),
    retention: () => api.retentionPolicies(),
    devices: () => api.devices(100),
    farms: () => api.twinFarms(),
  });
  const [deviceId, setDeviceId] = useState("");
  const [soil, setSoil] = useState<GenericRecord[]>([]);
  const [env, setEnv] = useState<GenericRecord[]>([]);
  const [history, setHistory] = useState<GenericRecord[]>([]);
  const [retentionDays, setRetentionDays] = useState("");
  const [archive, setArchive] = useState(true);
  const [autoDelete, setAutoDelete] = useState(false);
  const [selectedTable, setSelectedTable] = useState("");

  const devices = asArray(m.data.devices as { items?: GenericRecord[] });
  const farms = asArray(m.data.farms as { items?: GenericRecord[] });

  useEffect(() => {
    if (!deviceId) return;
    let active = true;
    void Promise.allSettled([api.soilHistory(deviceId, 100), api.environmentHistory(deviceId, 100)]).then(([s, e]) => {
      if (!active) return;
      if (s.status === "fulfilled") setSoil(asArray(s.value));
      if (e.status === "fulfilled") setEnv(asArray(e.value));
    });
    return () => { active = false; };
  }, [deviceId]);

  useEffect(() => {
    if (!farms.length) return;
    void api.twinFarmHistory(Number(farms[0].farm_id), 100)
      .then((r) => setHistory(asArray(r.items) as unknown as GenericRecord[]))
      .catch(() => setHistory([]));
  }, [farms]);

  const aggregates = asArray(m.data.aggregates as GenericRecord[]);
  const retention = asArray(m.data.retention as GenericRecord[]);

  return (
    <ModuleShell code="FM14" title="Historical Data and Analytics"
      description="M14 computed aggregates, retention policies and real telemetry trend charts from backend history."
      loading={m.loading} success={m.notice} errors={m.errors} onRefresh={() => void m.refresh()}
      actions={<button type="button" className="btn ghost small" onClick={async () => {
        try { await m.run(() => api.rebuildAnalytics(), "Analytics aggregates rebuilt."); }
        catch (err) { m.showError(err); }
      }}>Rebuild aggregates</button>}>
      <div className="ops-grid">
        <div className="detail-stack">
          <Card title="Telemetry trends" subtitle="Select a device to chart its real recorded history">
            <SelectField label="Device" value={deviceId} onChange={setDeviceId}
              options={[{ value: "", label: "Select a device…" }, ...devices.map((d) => ({ value: String(d.device_id), label: `${d.name ?? d.device_id} (${d.device_id})` }))]} />
            {!deviceId ? <EmptyState icon="📈" title="No device selected" message="Charts render only from actual stored readings." /> : (
              <div className="form-stack" style={{ marginTop: 12 }}>
                <LineChart title="Soil moisture" points={soil.map((r) => ({ label: String(r.recorded_at ?? ""), value: Number(r.soil_moisture_calibrated ?? r.soil_moisture_raw) }))} unit="%" />
                <LineChart title="Soil pH" points={soil.map((r) => ({ label: String(r.recorded_at ?? ""), value: Number(r.soil_ph_calibrated ?? r.soil_ph_raw) }))} color="#176B45" />
                <LineChart title="Temperature" points={env.map((r) => ({ label: String(r.recorded_at ?? ""), value: Number(r.temperature_c) }))} unit="°C" color="#845500" />
                <LineChart title="Humidity" points={env.map((r) => ({ label: String(r.recorded_at ?? ""), value: Number(r.humidity_percent) }))} unit="%" color="#185669" />
              </div>
            )}
          </Card>
          <Card title="Robot movement history" subtitle={`${history.length} recorded fixes`}>
            {!history.length ? <EmptyState icon="🧭" title="No movement history" message="Record GPS location telemetry to build a trail." /> :
              <LineChart title="Recorded fix sequence" points={history.map((h, i) => ({ label: String(h.received_at ?? ""), value: i + 1 }))} color="#185669" />}
          </Card>
        </div>
        <div className="detail-stack">
          <Card title="Computed aggregates" subtitle={`${aggregates.length} aggregate rows`}>
            <JsonTable rows={aggregates} empty="No aggregates computed yet. Use Rebuild aggregates." />
          </Card>
          <Card title="Retention policies" subtitle={`${retention.length} tables`}>
            <div className="entity-list">{retention.map((r, i) => (
              <div key={i} className="entity-row">
                <div><b>{String(r.table_name)}</b>
                  <div className="muted small">{String(r.retention_days ?? "")} days · archive {r.archive_enabled ? "on" : "off"} · auto-delete {r.auto_delete_enabled ? "on" : "off"}</div>
                </div>
                <button type="button" className="btn ghost small" onClick={() => {
                  setSelectedTable(String(r.table_name));
                  setRetentionDays(String(r.retention_days ?? ""));
                  setArchive(Boolean(r.archive_enabled));
                  setAutoDelete(Boolean(r.auto_delete_enabled));
                }}>Edit</button>
              </div>
            ))}</div>
            {selectedTable && <form className="form-stack subform" onSubmit={async (e) => {
              e.preventDefault();
              try {
                await m.run(() => api.updateRetentionPolicy(selectedTable, {
                  retention_days: Number(retentionDays), archive_enabled: archive, auto_delete_enabled: autoDelete,
                }), "Retention policy updated.");
                setSelectedTable("");
              } catch (err) { m.showError(err); }
            }}>
              <h4 className="subhead">Edit {selectedTable}</h4>
              <div className="form-row">
                <TextField label="Retention days" type="number" min={1} value={retentionDays} onChange={setRetentionDays} required />
              </div>
              <label className="check-row"><input type="checkbox" checked={archive} onChange={(e) => setArchive(e.target.checked)} /> Archive enabled</label>
              <label className="check-row"><input type="checkbox" checked={autoDelete} onChange={(e) => setAutoDelete(e.target.checked)} /> Auto-delete enabled</label>
              <button type="submit" className="btn ghost small">Save policy</button>
            </form>}
          </Card>
        </div>
      </div>
    </ModuleShell>
  );
}
