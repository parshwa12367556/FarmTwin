import { useState, type FormEvent } from "react";
import { api } from "../api";
import type { GenericRecord } from "../types";
import { asArray, newMessageId, nowIso } from "../utils";
import { ModuleShell } from "../components/ModuleShell";
import { useModuleData } from "../components/hooks";
import { DeviceAuthFields, useDeviceAuth } from "../components/DeviceAuthPicker";
import { LineChart } from "../components/Chart";
import { Card, EmptyState, JsonTable, SelectField, TextField } from "../components/ui";

export function FM05_Environment() {
  const m = useModuleData({ latest: () => api.environmentLatest(50) });
  const dauth = useDeviceAuth();
  const [msgId, setMsgId] = useState(newMessageId());
  const [ts, setTs] = useState(nowIso());
  const [source, setSource] = useState("measured");
  const [temp, setTemp] = useState("");
  const [humidity, setHumidity] = useState("");
  const [rain, setRain] = useState("dry");
  const [historyDevice, setHistoryDevice] = useState("");
  const [history, setHistory] = useState<GenericRecord[]>([]);
  const [thresholds, setThresholds] = useState<GenericRecord | null>(null);
  const [pw, setPw] = useState("");
  const [tMin, setTMin] = useState("");
  const [tMax, setTMax] = useState("");
  const [hMin, setHMin] = useState("");
  const [hMax, setHMax] = useState("");

  const latest = asArray(m.data.latest as { items?: GenericRecord[] });

  async function inspect(id: string) {
    setHistoryDevice(id);
    if (!id) return;
    const [h, th] = await Promise.allSettled([api.environmentHistory(id, 100), api.environmentThresholds(id)]);
    if (h.status === "fulfilled") setHistory(asArray(h.value));
    if (th.status === "fulfilled") {
      const v = th.value as GenericRecord;
      setThresholds(v);
      setTMin(v.temperature_min_c != null ? String(v.temperature_min_c) : "");
      setTMax(v.temperature_max_c != null ? String(v.temperature_max_c) : "");
      setHMin(v.humidity_min_percent != null ? String(v.humidity_min_percent) : "");
      setHMax(v.humidity_max_percent != null ? String(v.humidity_max_percent) : "");
    }
  }

  return (
    <ModuleShell title="Environmental Monitoring"
      description="Temperature, humidity, and rainfall readings, freshness status, and per-device thresholds."
      loading={m.loading} success={m.notice} errors={m.errors} onRefresh={() => void m.refresh()}>
      <div className="ops-grid">
        <div className="detail-stack">
          <Card title="Ingest environment telemetry" subtitle="Device environment reading payload">
            <form className="form-stack" onSubmit={async (e: FormEvent) => {
              e.preventDefault();
              const auth = dauth.auth();
              if (!auth) return;
              try {
                await m.run(() => api.ingestEnvironment(auth.deviceId, auth.deviceSecret, {
                  schema_version: "1", msg_id: msgId, ts, source,
                  temperature_c: temp === "" ? null : Number(temp),
                  humidity_percent: humidity === "" ? null : Number(humidity),
                  rain_status: rain,
                }), "Environment telemetry ingested.");
                setMsgId(newMessageId()); setTs(nowIso()); setTemp(""); setHumidity("");
              } catch (err) { m.showError(err); }
            }}>
              <DeviceAuthFields {...dauth} />
              <div className="form-row">
                <TextField label="msg_id" value={msgId} onChange={setMsgId} required />
                <TextField label="Timestamp (UTC ISO)" value={ts} onChange={setTs} required />
              </div>
              <SelectField label="Source" value={source} onChange={setSource}
                options={[{ value: "measured", label: "measured" }, { value: "simulated", label: "simulated" }]} />
              <div className="form-row">
                <TextField label="Temperature (°C)" type="number" step="any" value={temp} onChange={setTemp} />
                <TextField label="Humidity (%)" type="number" step="any" min={0} max={100} value={humidity} onChange={setHumidity} />
                <SelectField label="Rain" value={rain} onChange={setRain}
                  options={[{ value: "dry", label: "Dry" }, { value: "rain", label: "Rain" }]} />
              </div>
              <button type="submit" className="btn primary" disabled={!dauth.auth()}>Ingest environment reading</button>
            </form>
          </Card>

          <Card title="Thresholds" subtitle="Select a device to set temperature/humidity limits">
            <SelectField label="Device" value={historyDevice} onChange={(v) => void inspect(v)} options={[{ value: "", label: "Select a device…" }, ...dauth.options.slice(1)]} />
            {historyDevice && <div className="form-stack">
              <p className="small muted">{thresholds?.configured ? "Custom thresholds configured" : "Using default thresholds"}</p>
              <div className="form-row">
                <TextField label="Temp min (°C)" type="number" step="any" value={tMin} onChange={setTMin} />
                <TextField label="Temp max (°C)" type="number" step="any" value={tMax} onChange={setTMax} />
              </div>
              <div className="form-row">
                <TextField label="Humidity min (%)" type="number" step="any" value={hMin} onChange={setHMin} />
                <TextField label="Humidity max (%)" type="number" step="any" value={hMax} onChange={setHMax} />
              </div>
              <TextField label="Current password" type="password" value={pw} onChange={setPw} required autoComplete="current-password" />
              <button type="button" className="btn ghost small" onClick={async () => {
                try {
                  await m.run(() => api.updateEnvironmentThresholds(historyDevice, {
                    temperature_min_c: tMin ? Number(tMin) : null,
                    temperature_max_c: tMax ? Number(tMax) : null,
                    humidity_min_percent: hMin ? Number(hMin) : null,
                    humidity_max_percent: hMax ? Number(hMax) : null,
                    current_password: pw,
                  }), "Environment thresholds updated.");
                } catch (err) { m.showError(err); }
              }}>Save thresholds</button>
            </div>}
          </Card>
        </div>

        <div className="detail-stack">
          <Card title="Latest environmental readings" subtitle={`${latest.length} devices`}>
            <JsonTable rows={latest} empty="No environment telemetry ingested yet." />
          </Card>
          <Card title="History" subtitle={`${history.length} readings`}>
            {!history.length ? <EmptyState icon="weather" title="No history" message="Select a device with readings to plot trends." /> : (
              <>
                <LineChart title="Temperature" points={history.map((r) => ({ label: String(r.recorded_at ?? ""), value: Number(r.temperature_c) }))} unit="°C" color="#845500" />
                <LineChart title="Humidity" points={history.map((r) => ({ label: String(r.recorded_at ?? ""), value: Number(r.humidity_percent) }))} unit="%" color="#185669" />
              </>
            )}
          </Card>
        </div>
      </div>
    </ModuleShell>
  );
}
