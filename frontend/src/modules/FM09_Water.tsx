import { useEffect, useState, type FormEvent } from "react";
import { api } from "../api";
import type { GenericRecord } from "../types";
import { asArray, newMessageId, nowIso } from "../utils";
import { ModuleShell } from "../components/ModuleShell";
import { useModuleData } from "../components/hooks";
import { LineChart } from "../components/Chart";
import { Card, EmptyState, JsonTable, SelectField, TextField } from "../components/ui";

export function FM09_Water() {
  const m = useModuleData({
    devices: () => api.devices(100),
    waterOverview: () => api.waterOverview(),
  });
  const [deviceId, setDeviceId] = useState("");
  const [latest, setLatest] = useState<GenericRecord | null>(null);
  const [msgId, setMsgId] = useState(newMessageId());
  const [ts, setTs] = useState(nowIso());
  const [source, setSource] = useState("measured");
  const [tank, setTank] = useState("");
  const [flow, setFlow] = useState("");
  const [minTank, setMinTank] = useState("");
  const [critTank, setCritTank] = useState("");
  const [maxFlow, setMaxFlow] = useState("");

  const devices = asArray(m.data.devices as { items?: GenericRecord[] });
  const overview = (m.data.waterOverview || {}) as GenericRecord;

  async function inspect(id: string) {
    setDeviceId(id);
    if (!id) return;
    try { setLatest(await api.waterLatest(id)); }
    catch (err) { m.showError(err); }
  }

  useEffect(() => { if (!deviceId && devices.length) void inspect(String(devices[0].device_id)); }, [devices, deviceId]);

  return (
    <ModuleShell code="FM09" title="Water Tank and Flow Management"
      description="M09 tank level, flow rate, consumption and threshold configuration."
      loading={m.loading} success={m.notice} errors={m.errors} onRefresh={() => void m.refresh()}>
      <div className="stat-grid">
        <div className="stat-tile"><span className="stat-label">Tank level</span><span className="stat-value">{overview.tank_level_percent != null ? `${overview.tank_level_percent}%` : "No reading"}</span></div>
        <div className="stat-tile"><span className="stat-label">Available water</span><span className="stat-value">{overview.water_available_liters != null ? `${overview.water_available_liters} L` : "—"}</span></div>
        <div className="stat-tile"><span className="stat-label">Flow rate</span><span className="stat-value">{overview.flow_rate_liters_per_minute != null ? `${overview.flow_rate_liters_per_minute} L/min` : "—"}</span></div>
      </div>
      <div className="ops-grid">
        <Card title="Ingest water readings" subtitle="M09 tank / flow endpoints">
          <div className="form-stack">
            <SelectField label="Device" value={deviceId} onChange={(v) => void inspect(v)}
              options={[{ value: "", label: "Select a device…" }, ...devices.map((d) => ({ value: String(d.device_id), label: `${d.name ?? d.device_id} (${d.device_id})` }))]} />
            <div className="form-row">
              <TextField label="message_id" value={msgId} onChange={setMsgId} required />
              <TextField label="recorded_at (UTC ISO)" value={ts} onChange={setTs} required />
            </div>
            <SelectField label="Source" value={source} onChange={setSource}
              options={[{ value: "measured", label: "measured" }, { value: "simulated", label: "simulated" }]} />
            <div className="form-row">
              <TextField label="Tank level (%)" type="number" step="any" min={0} max={100} value={tank} onChange={setTank} />
              <TextField label="Flow rate (L/min)" type="number" step="any" min={0} value={flow} onChange={setFlow} />
            </div>
            <div className="row-actions">
              <button type="button" className="btn primary small" disabled={!deviceId || !tank} onClick={async () => {
                try {
                  await m.run(() => api.ingestTankReading(deviceId, { message_id: msgId, recorded_at: ts, source, tank_level_percent: Number(tank) }), "Tank reading ingested.");
                  setMsgId(newMessageId()); setTs(nowIso()); void inspect(deviceId);
                } catch (err) { m.showError(err); }
              }}>Ingest tank reading</button>
              <button type="button" className="btn ghost small" disabled={!deviceId || !flow} onClick={async () => {
                try {
                  await m.run(() => api.ingestFlowReading(deviceId, { message_id: msgId, recorded_at: ts, source, flow_rate_lpm: Number(flow) }), "Flow reading ingested.");
                  setMsgId(newMessageId()); setTs(nowIso()); void inspect(deviceId);
                } catch (err) { m.showError(err); }
              }}>Ingest flow reading</button>
            </div>
            <h4 className="subhead">Thresholds</h4>
            <div className="form-row">
              <TextField label="Min tank (%)" type="number" step="any" value={minTank} onChange={setMinTank} />
              <TextField label="Critical tank (%)" type="number" step="any" value={critTank} onChange={setCritTank} />
              <TextField label="Max flow (L/min)" type="number" step="any" value={maxFlow} onChange={setMaxFlow} />
            </div>
            <button type="button" className="btn ghost small" disabled={!deviceId} onClick={async () => {
              try {
                await m.run(() => api.updateWaterThresholds(deviceId, {
                  min_tank_level_percent: minTank ? Number(minTank) : null,
                  critical_tank_level_percent: critTank ? Number(critTank) : null,
                  max_flow_rate_lpm: maxFlow ? Number(maxFlow) : null,
                }), "Water thresholds saved.");
              } catch (err) { m.showError(err); }
            }}>Save thresholds</button>
          </div>
        </Card>
        <div className="detail-stack">
          <Card title="Latest device water state" subtitle={deviceId || "Select a device"}>
            {!latest || (!latest.tank && !latest.flow)
              ? <EmptyState icon="💧" title="No water readings" message="Ingest tank or flow readings for this device." />
              : <JsonTable rows={[latest.tank, latest.flow].filter(Boolean) as GenericRecord[]} />}
          </Card>
          <Card title="Consumption summary">
            <JsonTable rows={overview.consumption_summary ? [overview.consumption_summary as GenericRecord] : []}
              empty="No consumption summary available yet." />
          </Card>
        </div>
      </div>
    </ModuleShell>
  );
}
