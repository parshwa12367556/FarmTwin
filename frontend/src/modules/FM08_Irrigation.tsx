import { useEffect, useState, type FormEvent } from "react";
import { api } from "../api";
import type { GenericRecord } from "../types";
import { asArray } from "../utils";
import { ModuleShell } from "../components/ModuleShell";
import { useModuleData } from "../components/hooks";
import { Badge, Card, EmptyState, JsonTable, SelectField, TextField } from "../components/ui";

export function FM08_Irrigation() {
  const m = useModuleData({
    devices: () => api.devices(100),
    zones: () => api.farmZones(),
    irrigationOverview: () => api.irrigationOverview(),
  });
  const [deviceId, setDeviceId] = useState("");
  const [events, setEvents] = useState<GenericRecord[]>([]);
  const [schedules, setSchedules] = useState<GenericRecord[]>([]);
  const [settings, setSettings] = useState<GenericRecord | null>(null);
  const [action, setAction] = useState("start");
  const [mode, setMode] = useState("manual");
  const [duration, setDuration] = useState("300");
  const [zoneId, setZoneId] = useState("");
  const [name, setName] = useState("");
  const [startTime, setStartTime] = useState("06:00");
  const [autoMode, setAutoMode] = useState(false);
  const [rainLockout, setRainLockout] = useState(true);
  const [minMoisture, setMinMoisture] = useState("30");
  const [maxMoisture, setMaxMoisture] = useState("70");
  const [maxDuration, setMaxDuration] = useState("600");
  const [cooldown, setCooldown] = useState("300");
  const [minTank, setMinTank] = useState("15");

  const devices = asArray(m.data.devices as { items?: GenericRecord[] });
  const zones = asArray(m.data.zones as GenericRecord[]);

  async function inspect(id: string) {
    setDeviceId(id);
    if (!id) return;
    const [e, s, st] = await Promise.allSettled([
      api.irrigationEvents(id, 50), api.irrigationSchedules(id), api.irrigationSettings(id),
    ]);
    if (e.status === "fulfilled") setEvents(asArray(e.value));
    if (s.status === "fulfilled") setSchedules(asArray(s.value));
    if (st.status === "fulfilled") {
      const v = st.value as GenericRecord;
      setSettings(v);
      setAutoMode(Boolean(v.auto_mode_enabled));
      setRainLockout(Boolean(v.rain_lockout_enabled));
      if (v.min_moisture_percent != null) setMinMoisture(String(v.min_moisture_percent));
      if (v.max_moisture_percent != null) setMaxMoisture(String(v.max_moisture_percent));
      if (v.max_duration_seconds != null) setMaxDuration(String(v.max_duration_seconds));
      if (v.cooldown_seconds != null) setCooldown(String(v.cooldown_seconds));
      if (v.min_tank_level_percent != null) setMinTank(String(v.min_tank_level_percent));
    }
  }

  useEffect(() => { if (!deviceId && devices.length) void inspect(String(devices[0].device_id)); }, [devices, deviceId]);

  return (
    <ModuleShell code="FM08" title="Smart Irrigation Management"
      description="M08 irrigation events, schedules and automatic irrigation settings for registered devices."
      loading={m.loading} success={m.notice} errors={m.errors} onRefresh={() => void m.refresh()}>
      <div className="stat-grid">
        <div className="stat-tile"><span className="stat-label">System</span><span className="stat-value">{String(((m.data.irrigationOverview as GenericRecord | undefined)?.irrigation_system_status) ?? "—")}</span></div>
        <div className="stat-tile"><span className="stat-label">Pump</span><span className="stat-value">{String(((m.data.irrigationOverview as GenericRecord | undefined)?.pump_status) ?? "—")}</span></div>
      </div>
      <div className="ops-grid">
        <div className="detail-stack">
          <Card title="Irrigation controls" subtitle="Device-scoped M08 actions">
            <div className="form-stack">
              <SelectField label="Device" value={deviceId} onChange={(v) => void inspect(v)}
                options={[{ value: "", label: "Select a device…" }, ...devices.map((d) => ({ value: String(d.device_id), label: `${String(d.name ?? d.device_id)} (${String(d.device_id)})` }))]} />
              <div className="form-row">
                <SelectField label="Action" value={action} onChange={setAction}
                  options={["start", "stop", "auto_start", "auto_stop"].map((v) => ({ value: v, label: v }))} />
                <SelectField label="Mode" value={mode} onChange={setMode}
                  options={["manual", "scheduled", "auto"].map((v) => ({ value: v, label: v }))} />
                <TextField label="Duration (s)" type="number" min={1} max={3600} value={duration} onChange={setDuration} />
              </div>
              <SelectField label="Farm zone" value={zoneId} onChange={setZoneId}
                options={[{ value: "", label: "No zone" }, ...zones.map((z) => ({ value: String(z.zone_id), label: String(z.name ?? z.zone_id) }))]} />
              <button type="button" className="btn primary" disabled={!deviceId} onClick={async () => {
                try {
                  await m.run(() => api.createIrrigationEvent(deviceId, {
                    action, mode, duration_seconds: action.includes("start") ? Number(duration) : null,
                    farm_zone_id: zoneId ? Number(zoneId) : null,
                  }), "Irrigation event recorded.");
                  void inspect(deviceId);
                } catch (err) { m.showError(err); }
              }}>Send irrigation event</button>
            </div>
            <h4 className="subhead">Create schedule</h4>
            <form className="form-stack" onSubmit={async (e: FormEvent) => {
              e.preventDefault();
              try {
                await m.run(() => api.createIrrigationSchedule(deviceId, {
                  name, start_time_utc: startTime, duration_seconds: Number(duration),
                }), "Irrigation schedule created.");
                setName(""); void inspect(deviceId);
              } catch (err) { m.showError(err); }
            }}>
              <div className="form-row">
                <TextField label="Schedule name" value={name} onChange={setName} required />
                <TextField label="Start time (HH:MM UTC)" value={startTime} onChange={setStartTime} required hint="HH:MM" />
              </div>
              <button type="submit" className="btn ghost small" disabled={!deviceId}>Create schedule</button>
            </form>
          </Card>

          <Card title="Automatic irrigation settings" subtitle={settings?.configured ? "Configured for device" : "Defaults"}>
            <div className="form-stack">
              <label className="check-row"><input type="checkbox" checked={autoMode} onChange={(e) => setAutoMode(e.target.checked)} /> Auto mode enabled</label>
              <label className="check-row"><input type="checkbox" checked={rainLockout} onChange={(e) => setRainLockout(e.target.checked)} /> Rain lockout</label>
              <div className="form-row">
                <TextField label="Min moisture (%)" type="number" step="any" value={minMoisture} onChange={setMinMoisture} />
                <TextField label="Max moisture (%)" type="number" step="any" value={maxMoisture} onChange={setMaxMoisture} />
                <TextField label="Max duration (s)" type="number" value={maxDuration} onChange={setMaxDuration} />
              </div>
              <div className="form-row">
                <TextField label="Cooldown (s)" type="number" value={cooldown} onChange={setCooldown} />
                <TextField label="Min tank level (%)" type="number" step="any" value={minTank} onChange={setMinTank} />
              </div>
              <button type="button" className="btn ghost small" disabled={!deviceId} onClick={async () => {
                try {
                  await m.run(() => api.updateIrrigationSettings(deviceId, {
                    auto_mode_enabled: autoMode, rain_lockout_enabled: rainLockout,
                    min_moisture_percent: Number(minMoisture), max_moisture_percent: Number(maxMoisture),
                    max_duration_seconds: Number(maxDuration), cooldown_seconds: Number(cooldown),
                    min_tank_level_percent: Number(minTank),
                  }), "Irrigation settings saved.");
                } catch (err) { m.showError(err); }
              }}>Save settings</button>
            </div>
          </Card>
        </div>

        <div className="detail-stack">
          <Card title="Irrigation events" subtitle={`${events.length} records`}>
            {!events.length ? <EmptyState icon="💦" title="No events" message="No irrigation events recorded for this device." /> :
              <div className="entity-list">{events.map((e, i) => (
                <div key={i} className="entity-row"><div><b>{String(e.action)}</b> <Badge value={e.status ? String(e.status) : null} />
                  <div className="muted small">{String(e.mode ?? "")} · {String(e.recorded_at ?? "")}</div></div></div>
              ))}</div>}
          </Card>
          <Card title="Schedules" subtitle={`${schedules.length} configured`}>
            <JsonTable rows={schedules} empty="No irrigation schedules configured." />
          </Card>
        </div>
      </div>
    </ModuleShell>
  );
}
