import { useState, type FormEvent } from "react";
import { api } from "../api";
import type { GenericRecord } from "../types";
import { asArray, fmtTime, newMessageId, nowIso } from "../utils";
import { ModuleShell } from "../components/ModuleShell";
import { useModuleData } from "../components/hooks";
import { DeviceAuthFields, useDeviceAuth } from "../components/DeviceAuthPicker";
import { LineChart } from "../components/Chart";
import { Card, EmptyState, JsonTable, SelectField, TextField } from "../components/ui";

export function FM04_Soil() {
  const m = useModuleData({
    latest: () => api.soilLatest(50),
    profiles: () => api.cropProfiles(),
  });
  const dauth = useDeviceAuth();
  const [historyDevice, setHistoryDevice] = useState("");
  const [history, setHistory] = useState<GenericRecord[]>([]);
  const [historyError, setHistoryError] = useState("");
  const [thresholds, setThresholds] = useState<GenericRecord | null>(null);
  const [calibration, setCalibration] = useState<GenericRecord | null>(null);
  const [pw, setPw] = useState("");
  const [msgId, setMsgId] = useState(newMessageId());
  const [ts, setTs] = useState(nowIso());
  const [source, setSource] = useState("measured");
  const [moisture, setMoisture] = useState("");
  const [ph, setPh] = useState("");
  const [tMin, setTMin] = useState("");
  const [tMax, setTMax] = useState("");
  const [pMin, setPMin] = useState("");
  const [pMax, setPMax] = useState("");
  const [slope, setSlope] = useState("1");
  const [offset, setOffset] = useState("0");
  const [phSlope, setPhSlope] = useState("1");
  const [phOffset, setPhOffset] = useState("0");

  const latest = asArray(m.data.latest as { items?: GenericRecord[] });
  const profiles = asArray(m.data.profiles as { items?: GenericRecord[] });
  const deviceOptions = dauth.options;

  async function inspect(deviceId: string) {
    setHistoryDevice(deviceId);
    setHistoryError("");
    if (!deviceId) return;
    const [h, th, cal] = await Promise.allSettled([
      api.soilHistory(deviceId, 100), api.soilThresholds(deviceId), api.soilCalibration(deviceId),
    ]);
    if (h.status === "fulfilled") setHistory(asArray(h.value));
    else setHistoryError(h.reason instanceof Error ? h.reason.message : "Failed to load history");
    if (th.status === "fulfilled") {
      const v = th.value as GenericRecord;
      setThresholds(v);
      setTMin(v.moisture_min_percent != null ? String(v.moisture_min_percent) : "");
      setTMax(v.moisture_max_percent != null ? String(v.moisture_max_percent) : "");
      setPMin(v.ph_min != null ? String(v.ph_min) : "");
      setPMax(v.ph_max != null ? String(v.ph_max) : "");
    }
    if (cal.status === "fulfilled") {
      const v = cal.value as GenericRecord;
      setCalibration(v);
      setSlope(v.moisture_slope != null ? String(v.moisture_slope) : "1");
      setOffset(v.moisture_offset != null ? String(v.moisture_offset) : "0");
      setPhSlope(v.ph_slope != null ? String(v.ph_slope) : "1");
      setPhOffset(v.ph_offset != null ? String(v.ph_offset) : "0");
    }
  }

  const moistureSeries = history.map((r) => ({
    label: String(r.recorded_at ?? ""),
    value: Number(r.soil_moisture_calibrated ?? r.soil_moisture_raw),
  })).filter((p) => Number.isFinite(p.value));
  const phSeries = history.map((r) => ({
    label: String(r.recorded_at ?? ""),
    value: Number(r.soil_ph_calibrated ?? r.soil_ph_raw),
  })).filter((p) => Number.isFinite(p.value));

  return (
    <ModuleShell title="Soil Health Monitoring"
      description="Soil moisture and pH readings, calibration, thresholds, and crop profiles from real device telemetry."
      loading={m.loading} success={m.notice} errors={m.errors} onRefresh={() => void m.refresh()}>
      <div className="ops-grid">
        <div className="detail-stack">
          <Card title="Ingest soil telemetry" subtitle="Requires X-Device-Id and the one-time device secret">
            <form className="form-stack" onSubmit={async (e: FormEvent) => {
              e.preventDefault();
              const auth = dauth.auth();
              if (!auth) return;
              try {
                await m.run(() => api.ingestSoil(auth.deviceId, auth.deviceSecret, {
                  schema_version: "1", msg_id: msgId, ts, source,
                  soil_moisture_percent: moisture === "" ? null : Number(moisture),
                  soil_ph: ph === "" ? null : Number(ph),
                }), "Soil telemetry ingested.");
                setMsgId(newMessageId()); setTs(nowIso()); setMoisture(""); setPh("");
              } catch (err) { m.showError(err); }
            }}>
              <DeviceAuthFields {...dauth} />
              <div className="form-row">
                <TextField label="msg_id" value={msgId} onChange={setMsgId} required />
                <TextField label="Timestamp (UTC ISO)" value={ts} onChange={setTs} required />
              </div>
              <SelectField label="Source" value={source} onChange={setSource}
                options={[{ value: "measured", label: "measured (real hardware)" }, { value: "simulated", label: "simulated (explicit)" }]} />
              <div className="form-row">
                <TextField label="Soil moisture (%)" type="number" step="any" min={0} max={100} value={moisture} onChange={setMoisture} />
                <TextField label="Soil pH" type="number" step="any" min={0} max={14} value={ph} onChange={setPh} />
              </div>
              <button type="submit" className="btn primary" disabled={!dauth.auth()}>Ingest soil reading</button>
            </form>
          </Card>

          <Card title="Device calibration & thresholds" subtitle="Select a device to inspect and configure">
            <SelectField label="Device" value={historyDevice} onChange={(v) => void inspect(v)} options={[{ value: "", label: "Select a device…" }, ...deviceOptions.slice(1)]} />
            <p className="small muted">{historyError}</p>
            {!historyDevice ? <EmptyState icon="soil" title="No device selected" message="Choose a registered device to view calibration and alarm limits." /> : (
              <div className="form-stack">
                <h4 className="subhead">Thresholds {thresholds?.configured ? "(configured)" : "(default)"}</h4>
                <div className="form-row">
                  <TextField label="Moisture min (%)" type="number" step="any" value={tMin} onChange={setTMin} />
                  <TextField label="Moisture max (%)" type="number" step="any" value={tMax} onChange={setTMax} />
                </div>
                <div className="form-row">
                  <TextField label="pH min" type="number" step="any" value={pMin} onChange={setPMin} />
                  <TextField label="pH max" type="number" step="any" value={pMax} onChange={setPMax} />
                </div>
                <TextField label="Current password" type="password" value={pw} onChange={setPw} required autoComplete="current-password" />
                <button type="button" className="btn ghost small" onClick={async () => {
                  try {
                    await m.run(() => api.updateSoilThresholds(historyDevice, {
                      moisture_min_percent: tMin ? Number(tMin) : null,
                      moisture_max_percent: tMax ? Number(tMax) : null,
                      ph_min: pMin ? Number(pMin) : null,
                      ph_max: pMax ? Number(pMax) : null,
                      current_password: pw,
                    }), "Soil thresholds updated.");
                  } catch (err) { m.showError(err); }
                }}>Save thresholds</button>

                <h4 className="subhead">Sensor calibration {calibration?.configured ? "(configured)" : "(default)"}</h4>
                <div className="form-row">
                  <TextField label="Moisture slope" type="number" step="any" value={slope} onChange={setSlope} required />
                  <TextField label="Moisture offset" type="number" step="any" value={offset} onChange={setOffset} required />
                </div>
                <div className="form-row">
                  <TextField label="pH slope" type="number" step="any" value={phSlope} onChange={setPhSlope} required />
                  <TextField label="pH offset" type="number" step="any" value={phOffset} onChange={setPhOffset} required />
                </div>
                <button type="button" className="btn ghost small" onClick={async () => {
                  try {
                    await m.run(() => api.updateSoilCalibration(historyDevice, {
                      moisture_slope: Number(slope), moisture_offset: Number(offset),
                      ph_slope: Number(phSlope), ph_offset: Number(phOffset),
                      calibrated_at: nowIso(), current_password: pw,
                    }), "Calibration saved.");
                  } catch (err) { m.showError(err); }
                }}>Save calibration</button>
              </div>
            )}
          </Card>
        </div>

        <div className="detail-stack">
          <Card title="Latest soil readings" subtitle={`${latest.length} devices`}>
            <JsonTable rows={latest} empty="No soil readings ingested yet." />
          </Card>
          <Card title="Soil history" subtitle={historyDevice ? `${history.length} readings · ${historyDevice}` : "Select a device to plot trends"}>
            {!history.length ? <EmptyState icon="chart" title="No history" message="Ingest readings to plot moisture and pH trends." /> : (
              <>
                <LineChart title="Soil moisture" points={moistureSeries} unit="%" />
                <LineChart title="Soil pH" points={phSeries} color="#176B45" />
              </>
            )}
          </Card>
          <Card title="Crop soil profiles" subtitle={`${profiles.length} configured crops`}>
            {profiles.length === 0 ? <EmptyState icon="soil" title="No crop profiles" message="Soil crop profiles appear here when configured in the backend." /> :
              <JsonTable rows={profiles} />}
          </Card>
          <Card title="Reading timestamps">
            <p className="small muted">Most recent: {fmtTime(String(latest[0]?.recorded_at ?? ""))}</p>
          </Card>
        </div>
      </div>
    </ModuleShell>
  );
}
