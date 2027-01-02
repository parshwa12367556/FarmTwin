import { useEffect, useState, type FormEvent } from "react";
import { api } from "../api";
import type { GenericRecord, RobotLocation, Selection, TwinLayers, TwinFarmSummary, TwinState } from "../types";
import { asArray, fmtTime, newMessageId, nowIso } from "../utils";
import { friendlyMessage } from "../featureNames";
import { ModuleShell } from "../components/ModuleShell";
import { useModuleData } from "../components/hooks";
import { DeviceAuthFields, useDeviceAuth } from "../components/DeviceAuthPicker";
import { FarmMap } from "../components/FarmMap";
import { TwinMap2D } from "../components/TwinMap2D";
import { Card, EmptyState, JsonTable, SelectField, TextField } from "../components/ui";

const ALL_LAYERS: TwinLayers = { zones: true, sensors: true, robots: true, history: true };

export function FM07_GpsMapping({ onGoSetup }: { onGoSetup: () => void }) {
  const m = useModuleData({
    farms: () => api.twinFarms(),
    boundary: () => api.farmBoundary(),
    zones: () => api.farmZones(),
    positions: () => api.farmPositions(),
    robots: () => api.robots(100),
  });
  const dauth = useDeviceAuth();
  const [state, setState] = useState<TwinState | null>(null);
  const [history, setHistory] = useState<RobotLocation[]>([]);
  const [selection, setSelection] = useState<Selection | null>(null);
  const [msgId, setMsgId] = useState(newMessageId());
  const [ts, setTs] = useState(nowIso());
  const [lat, setLat] = useState("");
  const [lon, setLon] = useState("");
  const [accuracy, setAccuracy] = useState("");
  const [heading, setHeading] = useState("");
  const [fixQuality, setFixQuality] = useState("3d");
  const [streamStatus, setStreamStatus] = useState("idle");
  const [mapView, setMapView] = useState<"labeled" | "projection">("labeled");
  const [robotUid, setRobotUid] = useState("");
  const [robotLocs, setRobotLocs] = useState<GenericRecord[]>([]);

  const farms = asArray(m.data.farms as { items?: TwinFarmSummary[] });
  const farmId = farms[0]?.farm_id ?? null;

  useEffect(() => {
    if (!farmId) { setState(null); setHistory([]); return; }
    let active = true;
    void Promise.allSettled([api.twinFarmState(farmId), api.twinFarmHistory(farmId, 100)]).then(([s, h]) => {
      if (!active) return;
      if (s.status === "fulfilled") setState(s.value);
      if (h.status === "fulfilled") setHistory(asArray((h.value as { items?: RobotLocation[] }).items || []));
    });
    const stop = api.streamTwinFarm(farmId, {
      onSnapshot: (p) => setState(p as unknown as TwinState),
      onEvent: (eventType, p) => {
        if (eventType === "state_updated" || eventType === "location_updated") setState(p as unknown as TwinState);
      },
      onStatus: (status, label) => setStreamStatus(label),
    });
    return () => { active = false; stop(); };
  }, [farmId]);

  async function loadRobotLocations(uid: string) {
    setRobotUid(uid);
    if (!uid) return;
    try {
      const res = await api.robotLocations(uid, 100);
      setRobotLocs(asArray(res.items) as unknown as GenericRecord[]);
    }
    catch (err) { m.showError(err); }
  }

  return (
    <ModuleShell title="GPS & Farm Mapping"
      description="Surveyed farm boundary, zones, sensor placements, robot GPS trails, and live location stream."
      loading={m.loading} success={m.notice} errors={m.errors} onRefresh={() => void m.refresh()}
      actions={<button type="button" className="btn ghost small" onClick={onGoSetup}>Setup geometry →</button>}>
      <div className="transport-bar">
        <span className="conn-pill"><i />{friendlyMessage(streamStatus)}</span>
        <span className="small muted">Live location stream · displays only registered coordinates</span>
        <span className="spacer" />
        <span className="small muted">{fmtTime(String(state?.generated_at ?? ""))}</span>
      </div>
      <div className="ops-grid">
        <div className="detail-stack">
          <Card title="Farm map" subtitle="Real saved boundary, zones, sensors and registered robot positions"
            actions={<div className="segmented compact-segmented">
              <button type="button" className={mapView === "labeled" ? "active" : ""} onClick={() => setMapView("labeled")}>Labeled map</button>
              <button type="button" className={mapView === "projection" ? "active" : ""} onClick={() => setMapView("projection")}>2D projection</button>
            </div>}>
            {!state ? <EmptyState icon="map" title="No farm geometry" message="Register a farm boundary in Setup to activate GPS mapping."
              action={<button type="button" className="btn primary" onClick={onGoSetup}>Set up farm</button>} /> : mapView === "labeled" ? (
              <FarmMap mode="view" state={state} history={history} layers={ALL_LAYERS} selection={selection}
                onSelect={setSelection} farms={farms} selectedFarmId={farmId} />
            ) : (
              <TwinMap2D state={state} history={history} layers={ALL_LAYERS} selection={selection} onSelect={setSelection} />
            )}
          </Card>
          <Card title="Ingest GPS location" subtitle="Device-authenticated location update">
            <form className="form-stack" onSubmit={async (e: FormEvent) => {
              e.preventDefault();
              const auth = dauth.auth();
              if (!auth) return;
              try {
                await m.run(() => api.ingestLocation(auth.deviceId, auth.deviceSecret, {
                  schema_version: "1", msg_id: msgId, ts,
                  latitude: Number(lat), longitude: Number(lon),
                  accuracy_meters: accuracy ? Number(accuracy) : null,
                  heading_degrees: heading ? Number(heading) : null,
                  fix_quality: fixQuality,
                }), "GPS location ingested — map updated.");
                setMsgId(newMessageId()); setTs(nowIso()); setLat(""); setLon("");
              } catch (err) { m.showError(err); }
            }}>
              <DeviceAuthFields {...dauth} />
              <div className="form-row">
                <TextField label="msg_id" value={msgId} onChange={setMsgId} required />
                <TextField label="Timestamp (UTC ISO)" value={ts} onChange={setTs} required />
              </div>
              <div className="form-row">
                <TextField label="Latitude" type="number" step="any" min={-90} max={90} value={lat} onChange={setLat} required />
                <TextField label="Longitude" type="number" step="any" min={-180} max={180} value={lon} onChange={setLon} required />
              </div>
              <div className="form-row">
                <TextField label="Accuracy (m)" type="number" step="any" min={0} value={accuracy} onChange={setAccuracy} />
                <TextField label="Heading (°)" type="number" step="any" min={0} max={360} value={heading} onChange={setHeading} />
                <SelectField label="Fix quality" value={fixQuality} onChange={setFixQuality}
                  options={["none", "2d", "3d", "dgps", "rtk", "unknown"].map((v) => ({ value: v, label: v }))} />
              </div>
              <button type="submit" className="btn primary" disabled={!dauth.auth()}>Ingest GPS location</button>
            </form>
          </Card>
        </div>

        <div className="detail-stack">
          <Card title="Registered geometry" subtitle="Saved farm boundary, zones, and sensor positions">
            <h4 className="subhead">Boundary</h4>
            <JsonTable rows={m.data.boundary ? [m.data.boundary as unknown as GenericRecord] : []} empty="No boundary registered." />
            <h4 className="subhead">Zones ({asArray(m.data.zones as GenericRecord[]).length})</h4>
            <JsonTable rows={asArray(m.data.zones as GenericRecord[])} empty="No zones defined." />
            <h4 className="subhead">Sensor positions ({asArray(m.data.positions as GenericRecord[]).length})</h4>
            <JsonTable rows={asArray(m.data.positions as GenericRecord[])} empty="No sensor positions registered." />
          </Card>
          <Card title="Robot location history" subtitle="Recorded GPS fixes">
            <SelectField label="Robot" value={robotUid} onChange={(v) => void loadRobotLocations(v)}
              options={[{ value: "", label: "Select a robot…" }, ...asArray(m.data.robots as { items?: GenericRecord[] }).map((r) => ({ value: String(r.robot_uid), label: String(r.name ?? r.robot_uid) }))]} />
            <JsonTable rows={robotLocs} empty="Select a robot to view recorded locations." />
          </Card>
          <Card title="Inspector" subtitle={selection ? `${selection.kind} · ${selection.id}` : "Click a shape on the map"}>
            {selection ? <JsonTable rows={[selection.data as unknown as GenericRecord]} /> : <p className="small muted">No selection.</p>}
          </Card>
        </div>
      </div>
    </ModuleShell>
  );
}
