import { useEffect, useState, type FormEvent } from "react";
import { api } from "../api";
import type { GenericRecord } from "../types";
import { asArray, newMessageId, nowIso } from "../utils";
import { ModuleShell } from "../components/ModuleShell";
import { useModuleData } from "../components/hooks";
import { Card, EmptyState, JsonTable, SelectField, TextField } from "../components/ui";

export function FM10_Power() {
  const m = useModuleData({
    devices: () => api.devices(100),
    powerOverview: () => api.powerOverview(),
  });
  const [deviceId, setDeviceId] = useState("");
  const [latest, setLatest] = useState<GenericRecord | null>(null);
  const [msgId, setMsgId] = useState(newMessageId());
  const [ts, setTs] = useState(nowIso());
  const [source, setSource] = useState("measured");
  const [battery, setBattery] = useState("");
  const [voltage, setVoltage] = useState("");
  const [solarV, setSolarV] = useState("");
  const [charging, setCharging] = useState("true");
  const [lowPct, setLowPct] = useState("");
  const [critPct, setCritPct] = useState("");
  const [lowV, setLowV] = useState("");

  const devices = asArray(m.data.devices as { items?: GenericRecord[] });
  const overview = (m.data.powerOverview || {}) as GenericRecord;

  async function inspect(id: string) {
    setDeviceId(id);
    if (!id) return;
    try { setLatest(await api.powerLatest(id)); }
    catch (err) { m.showError(err); }
  }

  useEffect(() => { if (!deviceId && devices.length) void inspect(String(devices[0].device_id)); }, [devices, deviceId]);

  return (
    <ModuleShell code="FM10" title="Battery and Solar Power Management"
      description="M10 battery percentage, voltage, solar charging state and power threshold configuration."
      loading={m.loading} success={m.notice} errors={m.errors} onRefresh={() => void m.refresh()}>
      <div className="stat-grid">
        <div className="stat-tile"><span className="stat-label">Battery</span><span className="stat-value">{overview.battery_percentage != null ? `${overview.battery_percentage}%` : "No reading"}</span></div>
        <div className="stat-tile"><span className="stat-label">Voltage</span><span className="stat-value">{overview.battery_voltage != null ? `${overview.battery_voltage} V` : "—"}</span></div>
        <div className="stat-tile"><span className="stat-label">Solar charging</span><span className="stat-value">{overview.solar_charging_status != null ? String(overview.solar_charging_status) : "—"}</span></div>
        <div className="stat-tile"><span className="stat-label">Power health</span><span className="stat-value">{overview.power_system_health != null ? String(overview.power_system_health) : "—"}</span></div>
      </div>
      <div className="ops-grid">
        <Card title="Ingest power reading" subtitle="M10 device-scoped endpoint">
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
              <TextField label="Battery (%)" type="number" step="any" min={0} max={100} value={battery} onChange={setBattery} />
              <TextField label="Battery voltage (V)" type="number" step="any" value={voltage} onChange={setVoltage} />
              <TextField label="Solar voltage (V)" type="number" step="any" value={solarV} onChange={setSolarV} />
              <SelectField label="Solar charging" value={charging} onChange={setCharging}
                options={[{ value: "true", label: "Charging" }, { value: "false", label: "Not charging" }]} />
            </div>
            <button type="button" className="btn primary" disabled={!deviceId} onClick={async () => {
              try {
                await m.run(() => api.ingestPowerReading(deviceId, {
                  message_id: msgId, recorded_at: ts, source,
                  battery_percent: battery ? Number(battery) : null,
                  battery_voltage: voltage ? Number(voltage) : null,
                  solar_voltage: solarV ? Number(solarV) : null,
                  solar_charging: charging === "true",
                }), "Power reading ingested.");
                setMsgId(newMessageId()); setTs(nowIso()); void inspect(deviceId);
              } catch (err) { m.showError(err); }
            }}>Ingest power reading</button>
            <h4 className="subhead">Thresholds</h4>
            <div className="form-row">
              <TextField label="Low battery (%)" type="number" step="any" value={lowPct} onChange={setLowPct} />
              <TextField label="Critical battery (%)" type="number" step="any" value={critPct} onChange={setCritPct} />
              <TextField label="Low voltage (V)" type="number" step="any" value={lowV} onChange={setLowV} />
            </div>
            <button type="button" className="btn ghost small" disabled={!deviceId} onClick={async () => {
              try {
                await m.run(() => api.updatePowerThresholds(deviceId, {
                  low_battery_percent: lowPct ? Number(lowPct) : null,
                  critical_battery_percent: critPct ? Number(critPct) : null,
                  low_voltage: lowV ? Number(lowV) : null,
                }), "Power thresholds saved.");
              } catch (err) { m.showError(err); }
            }}>Save thresholds</button>
          </div>
        </Card>
        <Card title="Latest device power state" subtitle={deviceId || "Select a device"}>
          {!latest?.reading ? <EmptyState icon="🔋" title="No power reading" message="Ingest a battery/solar reading for this device." /> :
            <JsonTable rows={[latest.reading as GenericRecord]} />}
        </Card>
      </div>
    </ModuleShell>
  );
}
