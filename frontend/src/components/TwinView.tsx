import { useCallback, useEffect, useRef, useState } from "react";
import { api, subscribeSse } from "../api";
import type {
  RobotLocation, Selection, TwinFarmSummary, TwinLayers, TwinState,
} from "../types";
import { fmtAgo, fmtTime, fmtVal, pretty } from "../utils";
import { featureLabel, friendlyMessage } from "../featureNames";
import { FarmMap, type MapTileStatus } from "./FarmMap";
import { TwinScene3D } from "./TwinScene3D";
import { Badge, Card, EmptyState, ErrorBanner, KeyValue, Loading } from "./ui";
import { Icon } from "./icons";

type ViewMode = "split" | "2d" | "3d";
type TwinMapStatus = MapTileStatus | "not shown";

interface ActivityEntry {
  seq: number | null;
  type: string;
  at: string;
}

interface Props {
  onGoSetup: () => void;
  onGoOperations: () => void;
  code?: string;
  /** Farm selected in the global header context, when available. */
  globalFarmId?: number | null;
}

export function TwinView({ onGoSetup, onGoOperations, code = "FM11", globalFarmId = null }: Props) {
  const [farms, setFarms] = useState<TwinFarmSummary[]>([]);
  const [farmId, setFarmId] = useState<number | null>(null);
  const [state, setState] = useState<TwinState | null>(null);
  const [history, setHistory] = useState<RobotLocation[]>([]);
  const [selection, setSelection] = useState<Selection | null>(null);
  const [mode, setMode] = useState<ViewMode>("2d");
  const [mapStatus, setMapStatus] = useState<TwinMapStatus>("loading");
  const [layers, setLayers] = useState<TwinLayers>({ zones: true, sensors: true, robots: true, history: true });
  const [streamStatus, setStreamStatus] = useState<{ status: string; label: string }>({ status: "disconnected", label: "Idle" });
  const [activity, setActivity] = useState<ActivityEntry[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const refreshTimer = useRef<number | null>(null);
  const activeFarm = useRef<number | null>(null);
  const reportMapStatus = useCallback((status: MapTileStatus) => setMapStatus(status), []);

  const loadFarms = useCallback(async () => {
    try {
      const res = await api.twinFarms();
      setFarms(res.items || []);
      setFarmId((cur) => cur && res.items.some((f) => f.farm_id === cur) ? cur : (res.items[0]?.farm_id ?? null));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load twin farms");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { void loadFarms(); }, [loadFarms]);

  useEffect(() => {
    if (globalFarmId !== null) setFarmId(globalFarmId);
  }, [globalFarmId]);

  useEffect(() => {
    setMapStatus(mode === "3d" ? "not shown" : "loading");
  }, [mode]);

  const refreshState = useCallback(async (id: number, includeHistory = true) => {
    try {
      const s = await api.twinFarmState(id);
      if (activeFarm.current !== id) return;
      setState(s);
      setError("");
    } catch (err) {
      if (activeFarm.current === id) setError(err instanceof Error ? err.message : "Failed to load twin state");
    }
    if (includeHistory) {
      try {
        const h = await api.twinFarmHistory(id, 100);
        if (activeFarm.current === id) setHistory(h.items || []);
      } catch {
        // history:view permission may be absent; twin state still renders.
        if (activeFarm.current === id) setHistory([]);
      }
    }
  }, []);

  const scheduleRefresh = useCallback((id: number) => {
    if (refreshTimer.current !== null) window.clearTimeout(refreshTimer.current);
    refreshTimer.current = window.setTimeout(() => { void refreshState(id); }, 350);
  }, [refreshState]);

  useEffect(() => {
    activeFarm.current = farmId;
    setState(null);
    setHistory([]);
    setSelection(null);
    setActivity([]);
    if (refreshTimer.current !== null) window.clearTimeout(refreshTimer.current);
    if (farmId === null) {
      setState(null);
      setHistory([]);
      setMapStatus("unavailable");
      setStreamStatus({ status: "disconnected", label: "No farm selected" });
      return;
    }
    setLoading(true);
    void refreshState(farmId).finally(() => {
      if (activeFarm.current === farmId) setLoading(false);
    });

    const unsubscribe = subscribeSse(`/digital-twin/farms/${farmId}/stream`, {
      onStatus: (status, label) => setStreamStatus({ status, label }),
      onSnapshot: (payload) => {
        if (activeFarm.current !== farmId) return;
        const snap = payload as unknown as TwinState;
        if (snap && snap.farm) {
          setState(snap);
        }
        void refreshState(farmId, false);
      },
      onSync: () => {
        if (activeFarm.current !== farmId) return;
        scheduleRefresh(farmId);
      },
      onEvent: (eventType, payload) => {
        if (activeFarm.current !== farmId) return;
        const seq = typeof payload.seq === "number" ? payload.seq : null;
        setActivity((a) => [{ seq, type: eventType, at: new Date().toISOString() }, ...a].slice(0, 25));
        scheduleRefresh(farmId);
      },
      onFatal: (message) => setError(message),
      onAuthError: () => window.dispatchEvent(new CustomEvent("ft-unauthorized")),
    });
    return () => {
      unsubscribe();
      activeFarm.current = null;
      if (refreshTimer.current !== null) window.clearTimeout(refreshTimer.current);
    };
  }, [farmId, refreshState, scheduleRefresh]);

  function toggleLayer(key: keyof TwinLayers) {
    setLayers((prev) => ({ ...prev, [key]: !prev[key] }));
  }

  const locatedRobots = state?.robots.filter((r) => r.gps.location_available).length ?? 0;
  const positionedSensors = state?.sensors.filter((s) => s.position_available).length ?? 0;
  const connectedEquipment = state
    ? state.robots.filter((r) => r.online).length + state.sensors.filter((s) => s.online).length
    : 0;
  const registeredEquipment = state ? state.robots.length + state.sensors.length : 0;
  const sensorsWithReadings = state?.sensors.filter((s) => s.readings.length > 0).length ?? 0;

  return (
    <div className="twin-view">
      <div className="page-head">
        <div>
          <h1>Digital Twin</h1>
          <p className="muted">Explore saved farm geometry, registered zones, device positions, and verified telemetry. Stream and device status are shown separately.</p>
        </div>
        <div className="head-controls">
          <label className="inline-field">
            <span>Farm</span>
            <select value={farmId ?? ""} onChange={(e) => setFarmId(e.target.value ? Number(e.target.value) : null)}>
              {farms.length === 0 && <option value="">No registered farms</option>}
              {farms.map((f) => (
                <option key={f.farm_id} value={f.farm_id}>
                  {f.farm_name} ({fmtVal(f.area_acres, "acres")})
                </option>
              ))}
            </select>
          </label>
          <button type="button" className="btn ghost" onClick={() => farmId !== null && void refreshState(farmId)} disabled={farmId === null}>
            Refresh
          </button>
          <button type="button" className="btn primary" onClick={onGoSetup}>Setup real data</button>
        </div>
      </div>

      <div className="transport-bar">
        <span className={`conn-pill conn-${streamStatus.status}`}>
          <i /> {pretty(streamStatus.status)} · {friendlyMessage(streamStatus.label)}
        </span>
        {state && <>
          <Badge value={state.transport.mode === "interim_sse" ? "built-in stream" : state.transport.mode} />
          <span className="muted small" title={friendlyMessage(state.transport.note)}>{friendlyMessage(state.transport.note)}</span>
          <span className="spacer" />
          <span className="small muted">State generated {fmtTime(state.generated_at)}</span>
        </>}
      </div>

      <div className="twin-status-grid" aria-label="Digital Twin data status">
        <div className="twin-status-item">
          <span className="twin-status-label"><Icon name="map" size={14} /> Map tiles</span>
          <Badge value={state ? mapStatus : loading ? "loading" : "unavailable"} />
          <small>{mapStatus === "available" ? "Basemap loaded; not a device connection signal" : mapStatus === "not shown" ? "2D map is not currently shown" : "Basemap loading or unavailable"}</small>
        </div>
        <div className="twin-status-item">
          <span className="twin-status-label"><Icon name="farm" size={14} /> Farm boundary</span>
          <Badge value={state ? state.farm.boundary.length >= 3 ? state.farm.status : "unavailable" : loading ? "loading" : "unavailable"} />
          <small>{state ? `${state.farm.boundary.length} saved points` : "Selected farm geometry"}</small>
        </div>
        <div className="twin-status-item">
          <span className="twin-status-label"><Icon name="gps" size={14} /> Robot GPS</span>
          <Badge value={locatedRobots ? "available" : state?.robots.length ? "unavailable" : "not registered"} />
          <small>{locatedRobots ? `${locatedRobots} robot(s) with a position` : "No robot GPS position available"}</small>
        </div>
        <div className="twin-status-item">
          <span className="twin-status-label"><Icon name="wifi" size={14} /> Backend-reported status</span>
          <Badge value={registeredEquipment ? connectedEquipment ? "online" : "offline" : "not registered"} />
          <small>{registeredEquipment ? `${connectedEquipment} reported online / ${registeredEquipment} registered` : "No devices or robots registered"}</small>
        </div>
        <div className="twin-status-item">
          <span className="twin-status-label"><Icon name="sensor" size={14} /> Sensor readings</span>
          <Badge value={sensorsWithReadings ? "available" : "unavailable"} />
          <small>{sensorsWithReadings ? `${sensorsWithReadings} sensor(s) with readings` : "No verified readings available"}</small>
        </div>
      </div>

      <ErrorBanner message={error} onRetry={() => farmId !== null && void refreshState(farmId)} />

      {loading && <Loading label="Loading digital twin state…" />}

      {!loading && !state && (
        <Card>
          <EmptyState
            icon="leaf"
            title={farmId === null ? "No farm selected" : "No farm boundary registered"}
            message={farmId === null
              ? "Select a registered farm or add its GPS boundary to open the Digital Twin."
              : "The Digital Twin uses saved farm geometry and backend-reported device data. Register a boundary to show the farm map and 3D view."}
            action={<button type="button" className="btn primary" onClick={onGoSetup}>Open setup wizard</button>}
          />
        </Card>
      )}

      {state && (
        <>
          <div className="twin-stats">
            <div className="stat-tile"><span className="stat-label">Farm area</span><span className="stat-value">{fmtVal(state.farm.area_acres, "acres")}</span><span className="stat-hint">{fmtVal(state.farm.area_sqm, "m²")} · rev {state.farm.revision}</span></div>
            <div className="stat-tile"><span className="stat-label">Zones</span><span className="stat-value">{state.zones.length}</span><span className="stat-hint">{state.zones.filter((z) => z.status === "active").length} active</span></div>
            <div className="stat-tile"><span className="stat-label">Robots</span><span className="stat-value">{state.robots.length}</span><span className="stat-hint">{locatedRobots} with GPS fix</span></div>
            <div className="stat-tile"><span className="stat-label">Sensors</span><span className="stat-value">{state.sensors.length}</span><span className="stat-hint">{positionedSensors} positioned</span></div>
            <div className="stat-tile"><span className="stat-label">Boundary status</span><span className="stat-value"><Badge value={state.farm.status} /></span><span className="stat-hint">Updated {fmtAgo(state.farm.updated_at)}</span></div>
          </div>

          <div className="viewport-toolbar">
            <div className="segmented">
              {(["3d", "split", "2d"] as ViewMode[]).map((m) => (
                <button key={m} type="button" className={mode === m ? "active" : ""} onClick={() => setMode(m)}>
                  {m === "3d" ? "3D scene" : m === "split" ? "Split (3D + map)" : "2D map"}
                </button>
              ))}
            </div>
            <div className="layer-toggles">
              {(Object.keys(layers) as Array<keyof TwinLayers>).map((key) => (
                <label key={key} className="toggle-chip">
                  <input type="checkbox" checked={layers[key]} onChange={() => toggleLayer(key)} />
                  {pretty(key)}
                </label>
              ))}
            </div>
          </div>

          <div className={`viewport-grid mode-${mode}`}>
            {(mode === "split" || mode === "2d") && (
              <Card title="2D real-world map" subtitle="Geoapify labeled basemap · exact saved boundary, zones, sensors and robot GPS" className="viewport-card">
                <FarmMap
                  mode="view"
                  state={state}
                  history={history}
                  layers={layers}
                  selection={selection}
                  onSelect={setSelection}
                  onMapStatusChange={reportMapStatus}
                  farms={farms}
                  selectedFarmId={farmId}
                  onSelectFarm={setFarmId}
                />
              </Card>
            )}
            {(mode === "split" || mode === "3d") && (
              <Card title="3D farm scene" subtitle="Interactive depth-sorted canvas · click objects to inspect" className="viewport-card">
                <TwinScene3D state={state} history={history} layers={layers} selection={selection} onSelect={setSelection} />
              </Card>
            )}
          </div>

          <details className="mobile-panel" open>
            <summary>Twin details &amp; inspector</summary>
          <div className="twin-detail-grid">
            <Card title="Inspector" subtitle={selection ? `${pretty(selection.kind)} · ${String(selection.id)}` : "Click a farm, zone, sensor or robot in the map or 3D scene"}>
              {!selection ? <EmptyState icon="shield" title="Nothing selected" message="Select an object on the 2D map or 3D scene to inspect its real backend state." /> :
                <TwinInspector selection={selection} onSelect={setSelection} />
              }
            </Card>
            <div className="detail-stack">
              <Card title="Connected services" subtitle="Live availability of farm data sources">
                <div className="chip-grid">
                  {state.modules.map((m) => (
                    <span key={m.module} className="module-chip" title={m.reason || m.name}>
                      <b>{featureLabel(m.module)}</b> <Badge value={m.status} />
                    </span>
                  ))}
                </div>
              </Card>
              <Card title="Equipment & subsystems" subtitle="Integration availability from backing modules">
                <div className="chip-grid">
                  {state.equipment.map((e) => (
                    <span key={e.equipment_id} className="module-chip" title={e.details}>
                      <b>{e.name}</b> <Badge value={e.status} />
                    </span>
                  ))}
                </div>
              </Card>
              <Card title="Stream events received" subtitle="Server-sent updates received in this session" actions={<span className="small muted">{activity.length} events</span>}>
                {activity.length === 0
                  ? <p className="muted small">Waiting for stream events…</p>
                  : <ul className="event-list">{activity.map((a, i) => (
                      <li key={i}><span className="mono">#{a.seq ?? "—"}</span> <Badge value={a.type} /> <span className="muted small">{fmtTime(a.at)}</span></li>
                    ))}</ul>}
              </Card>
            </div>
          </div>
          </details>

          <Card title="Digital Twin is read-only" subtitle="Use the authorized Operations screens for supported robot and irrigation workflows.">
            <div className="callout-row">
              <p className="muted small">Robot movement, emergency stop, irrigation, telemetry ingestion and safety faults are handled by their own permission-checked modules.</p>
              <button type="button" className="btn ghost" onClick={onGoOperations}>Open operations console</button>
            </div>
          </Card>
        </>
      )}
    </div>
  );
}

function TwinInspector({ selection, onSelect }: { selection: Selection; onSelect: (s: Selection | null) => void }) {
  switch (selection.kind) {
    case "farm": {
      const f = selection.data;
      return <KeyValue pairs={[
        ["Farm ID", f.farm_id], ["Name", f.farm_name], ["Utara number", f.utara_number ?? "—"],
        ["Area", fmtVal(f.area_acres, "acres")], ["Status", <Badge value={f.status} />], ["Revision", f.revision],
        ["Boundary points", f.boundary.length], ["Verified at", fmtTime(f.verified_at)],
        ["Updated", fmtTime(f.updated_at)],
      ]} />;
    }
    case "zone": {
      const z = selection.data;
      return <KeyValue pairs={[
        ["Zone ID", z.zone_id], ["Name", z.name], ["Type", pretty(z.zone_type)],
        ["Crop", z.crop ?? "—"], ["Status", <Badge value={z.status} />],
        ["Area", fmtVal(z.area_acres, "acres")], ["Vertices", z.boundary.length],
        ["Assigned sensors", z.sensor_ids.length ? z.sensor_ids.join(", ") : "None"],
      ]} />;
    }
    case "sensor": {
      const s = selection.data;
      return <>
        <KeyValue pairs={[
          ["Device ID", <code>{s.device_id}</code>], ["Name", s.device_name],
          ["Type", pretty(s.device_type)], ["Registration", <Badge value={s.registration_status} />],
          ["Connection", <Badge value={s.connection_status} />], ["Online", s.online ? "Yes" : "No"],
          ["Zone", s.farm_zone_name ?? "—"], ["Freshness", <Badge value={s.freshness} />],
          ["Position", s.position_available ? `${fmtVal(s.latitude)}, ${fmtVal(s.longitude)} (±${fmtVal(s.accuracy_meters, "m")})` : "No registered position"],
          ["Last reading", fmtAgo(s.last_reading_at)],
        ]} />
        <h4 className="subhead">Readings</h4>
        {s.readings.length === 0
          ? <p className="muted small">No telemetry ingested for this device yet.</p>
          : <div className="reading-grid">{s.readings.map((r, i) => (
              <div key={i} className="reading-tile">
                <span className="muted small">{r.label}</span>
                <b>{fmtVal(r.value, r.unit)}</b>
                <span className="small"><Badge value={r.freshness} /> {featureLabel(String(r.source_module ?? ""))}</span>
              </div>
            ))}</div>}
      </>;
    }
    case "robot": {
      const r = selection.data;
      return <>
        <KeyValue pairs={[
          ["Robot UID", <code>{r.robot_uid}</code>], ["Name", r.name], ["Model", r.model ?? "—"],
          ["Registration", <Badge value={r.registration_status} />], ["Operational", <Badge value={r.operational_status} />],
          ["Online", r.online ? "Yes" : "No"], ["Last comms", fmtAgo(r.last_communication_at)],
          ["Device ID", <code>{r.device_id ?? "—"}</code>],
          ["Movement", <Badge value={r.movement_state} />], ["Direction", pretty(r.direction)],
          ["Speed", fmtVal(r.speed_percent, "%")], ["E-Stop", r.emergency_stop_active ? "ACTIVE" : "Off"],
          ["Obstacle stop", r.obstacle_stop_active ? "ACTIVE" : "Off"],
          ["GPS", r.gps.location_available ? `${fmtVal(r.gps.latitude)}, ${fmtVal(r.gps.longitude)} · ${r.gps.freshness}` : "No fix"],
          ["Tank", fmtVal(r.subsystems.tank_level_percent, "%")], ["Battery", fmtVal(r.subsystems.battery_percent, "%")],
          ["Flow", fmtVal(r.subsystems.flow_rate_lpm, "L/min")], ["Power", pretty(r.subsystems.power_source_status)],
        ]} />
        <p className="muted small">{r.control_workflow_note}</p>
        <h4 className="subhead">Robot components</h4>
        <div className="component-list">{r.components.map((c) => (
          <button key={c.component_id} type="button" className="component-row"
            onClick={() => onSelect({ kind: "component", id: c.component_id, data: { name: c.name, status: c.status, source_module: c.source_module, details: c.details, robot: r } })}>
            <span>{c.name}</span><Badge value={c.status} />
          </button>
        ))}</div>
      </>;
    }
    case "component": {
      const c = selection.data;
      return <>
        <KeyValue pairs={[
          ["Component", c.name], ["Status", <Badge value={c.status} />], ["Source", featureLabel(String(c.source_module ?? ""))],
          ["Robot", c.robot.name], ["Details", c.details],
        ]} />
        <button type="button" className="link-btn" onClick={() => onSelect({ kind: "robot", id: c.robot.robot_uid, data: c.robot })}>
          ← Back to {c.robot.name}
        </button>
      </>;
    }
  }
}
