import { useCallback, useEffect, useState, type FormEvent } from "react";
import { api, saveDeviceSecret } from "../api";
import { DeviceAuthFields, useDeviceAuth, type DeviceAuth } from "./DeviceAuthPicker";
import type { CoordinatePoint, FarmBoundary, FarmZone, GenericRecord, SensorPosition, TwinFarmSummary, TwinState } from "../types";
import { computeBounds, fmtTime, fmtVal, formatAreaParts, newMessageId, nowIso, polygonAreaSqm, polygonIssues, pretty } from "../utils";
import { Badge, Card, EmptyState, ErrorBanner, JsonTable, Loading, SelectField, StatusMessage, TextField } from "./ui";
import { BoundaryMapPicker } from "./BoundaryMapPicker";

type SetupTab = "boundary" | "zones" | "devices" | "telemetry";

function CoordEditor({ points, onChange }: { points: CoordinatePoint[]; onChange: (p: CoordinatePoint[]) => void }) {
  function update(i: number, key: keyof CoordinatePoint, val: string) {
    const next = points.map((p, idx) => idx === i ? { ...p, [key]: val === "" ? NaN : Number(val) } : p);
    onChange(next);
  }
  const valid = points.length >= 4 && points.every((p) => Number.isFinite(p.latitude) && Number.isFinite(p.longitude)
    && p.latitude >= -90 && p.latitude <= 90 && p.longitude >= -180 && p.longitude <= 180);
  const area = valid ? polygonAreaSqm(points, computeBounds(points)) : null;
  return (
    <div className="coord-editor">
      <div className="coord-head">
        <span className="small muted">Polygon vertices (minimum 4, closed automatically)</span>
        <div className="row-actions">
          {area !== null && <span className="small muted">Preview: {formatAreaParts(area).hectares} · {formatAreaParts(area).acres}</span>}
          <button type="button" className="btn ghost small" onClick={() => onChange([...points, { latitude: NaN, longitude: NaN }])}>+ Add point</button>
          {points.length > 4 && <button type="button" className="btn ghost small" onClick={() => onChange(points.slice(0, -1))}>− Remove last</button>}
        </div>
      </div>
      <div className="coord-list">
        {points.map((p, i) => (
          <div key={i} className="coord-row">
            <span className="mono muted">#{i + 1}</span>
            <input type="number" step="any" placeholder="Latitude" aria-label={`Point ${i + 1} latitude`}
              value={Number.isFinite(p.latitude) ? p.latitude : ""} onChange={(e) => update(i, "latitude", e.target.value)} required />
            <input type="number" step="any" placeholder="Longitude" aria-label={`Point ${i + 1} longitude`}
              value={Number.isFinite(p.longitude) ? p.longitude : ""} onChange={(e) => update(i, "longitude", e.target.value)} required />
            <button type="button" className="icon-btn" title="Remove point" onClick={() => onChange(points.filter((_, idx) => idx !== i))}>×</button>
          </div>
        ))}
      </div>
    </div>
  );
}

const FOUR_POINTS = (): CoordinatePoint[] => [
  { latitude: NaN, longitude: NaN }, { latitude: NaN, longitude: NaN },
  { latitude: NaN, longitude: NaN }, { latitude: NaN, longitude: NaN },
];

export function SetupView({ onGoTwin, onBoundarySaved }: {
  onGoTwin?: () => void;
  onBoundarySaved?: () => void;
} = {}) {
  const [tab, setTab] = useState<SetupTab>("boundary");
  const [boundary, setBoundary] = useState<FarmBoundary | null>(null);
  const [zones, setZones] = useState<FarmZone[]>([]);
  const [positions, setPositions] = useState<SensorPosition[]>([]);
  const [robots, setRobots] = useState<GenericRecord[]>([]);
  const [devices, setDevices] = useState<GenericRecord[]>([]);
  const [mapFarms, setMapFarms] = useState<TwinFarmSummary[]>([]);
  const [twinRobots, setTwinRobots] = useState<TwinState["robots"]>([]);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    const res = await Promise.allSettled([
      api.farmBoundary(), api.farmZones(), api.farmPositions(), api.robots(), api.devices(),
      api.twinFarms(),
    ]);
    if (res[0].status === "fulfilled") setBoundary(res[0].value);
    if (res[1].status === "fulfilled") setZones(res[1].value);
    if (res[2].status === "fulfilled") setPositions(res[2].value);
    if (res[3].status === "fulfilled") setRobots(res[3].value.items || []);
    if (res[4].status === "fulfilled") setDevices(res[4].value.items || []);
    if (res[5].status === "fulfilled") {
      setMapFarms(res[5].value.items || []);
      const ownId = res[0].status === "fulfilled" && res[0].value ? res[0].value.farm_boundary_id : null;
      const farmId = (res[5].value.items || []).find((f) => f.farm_id === ownId)?.farm_id
        ?? (res[5].value.items || [])[0]?.farm_id;
      if (farmId !== undefined) {
        try {
          const st = await api.twinFarmState(farmId);
          setTwinRobots(st.robots || []);
        } catch { /* twin state permission may be absent; real robot GPS overlay stays empty */ }
      }
    }
    setError("");
    setLoading(false);
  }, []);

  useEffect(() => { void load(); }, [load]);

  async function run(fn: () => Promise<unknown>, success: string) {
    setError("");
    setNotice("");
    try {
      const result = await fn();
      setNotice(success);
      await load();
      return result;
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed");
      return null;
    }
  }

  return (
    <div className="setup-view">
      <div className="page-head">
        <div>
          <h1>Add Farm GPS Boundary &amp; Real Data Setup</h1>
          <p className="muted">Search real villages, streets and landmarks on the labeled Geoapify map, draw your farm perimeter, then add zones, devices and telemetry through the backend. No placeholders or synthetic data are created.</p>
        </div>
        <div className="head-controls">
          <button type="button" className="btn ghost" onClick={() => void load()}>Reload state</button>
        </div>
      </div>

      <div className="tabs">
        {([
          ["boundary", "1 · Farm boundary"],
          ["zones", "2 · Zones"],
          ["devices", "3 · Robots & sensors"],
          ["telemetry", "4 · Telemetry ingestion"],
        ] as Array<[SetupTab, string]>).map(([key, label]) => (
          <button key={key} type="button" className={tab === key ? "active" : ""} onClick={() => { setTab(key); setNotice(""); setError(""); }}>
            {label}
          </button>
        ))}
      </div>

      <ErrorBanner message={error} />
      <StatusMessage kind="success" text={notice} />
      {loading && <Loading label="Loading registered entities…" />}

      {tab === "boundary" && <BoundaryPanel boundary={boundary} run={run}
        zones={zones} positions={positions} robots={twinRobots} farms={mapFarms}
        onGoTwin={onGoTwin} onBoundarySaved={onBoundarySaved} />}
      {tab === "zones" && <ZonesPanel zones={zones} run={run} />}
      {tab === "devices" && <DevicesPanel robots={robots} devices={devices} positions={positions} zones={zones} run={run} />}
      {tab === "telemetry" && <TelemetryPanel zones={zones} run={run} />}
    </div>
  );
}

type RunFn = (fn: () => Promise<unknown>, success: string) => Promise<unknown>;

function BoundaryPanel({ boundary, run, zones, positions, robots, farms, onGoTwin, onBoundarySaved }: {
  boundary: FarmBoundary | null;
  run: RunFn;
  zones: FarmZone[];
  positions: SensorPosition[];
  robots: TwinState["robots"];
  farms: TwinFarmSummary[];
  onGoTwin?: () => void;
  onBoundarySaved?: () => void;
}) {
  const [farmName, setFarmName] = useState("");
  const [utara, setUtara] = useState("");
  const [reason, setReason] = useState("");
  const [points, setPoints] = useState<CoordinatePoint[]>([]);
  const [password, setPassword] = useState("");
  const [step, setStep] = useState<"draw" | "review">("draw");
  const [validation, setValidation] = useState("");
  const [prefilledKey, setPrefilledKey] = useState("");

  useEffect(() => {
    if (!boundary) return;
    const key = `${boundary.farm_boundary_id}:${boundary.revision}`;
    if (prefilledKey === key) return;
    setFarmName(boundary.farm_name);
    setUtara(boundary.utara_number || "");
    setPoints(boundary.boundary.map((p) => ({ ...p })));
    setPrefilledKey(key);
  }, [boundary, prefilledKey]);

  const valid = points.length >= 4 && points.every((p) =>
    Number.isFinite(p.latitude) && Number.isFinite(p.longitude)
    && p.latitude >= -90 && p.latitude <= 90 && p.longitude >= -180 && p.longitude <= 180);
  const area = valid ? polygonAreaSqm(points, computeBounds(points)) : null;
  const areaParts = formatAreaParts(area);

  function goReview() {
    if (!farmName.trim()) {
      setValidation("Farm name is required before reviewing the boundary.");
      return;
    }
    if (!valid) {
      setValidation("Draw or enter at least 4 valid latitude/longitude corners before reviewing.");
      return;
    }
    const issues = polygonIssues(points);
    if (issues.length) {
      setValidation(issues.join(" "));
      return;
    }
    setValidation("");
    setStep("review");
  }

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!farmName.trim() || !valid) {
      setValidation("Farm name and at least 4 valid boundary corners are required.");
      return;
    }
    setValidation("");
    const result = await run(
      () => boundary
        ? api.updateBoundary({ farm_name: farmName.trim(), boundary: points, utara_number: utara.trim() || null, change_reason: reason.trim() || null })
        : api.createBoundary({ farm_name: farmName.trim(), boundary: points, utara_number: utara.trim() || null, change_reason: reason.trim() || null }),
      boundary
        ? "Boundary revision saved. The Digital Twin now renders these exact coordinates."
        : "Farm boundary registered. The Digital Twin now renders these exact coordinates.",
    );
    if (result) {
      setStep("review");
      onBoundarySaved?.();
    }
  }

  return (
    <div>
      <div className="boundary-stepper" aria-label="Farm boundary registration steps">
        <span className={`boundary-step ${step === "draw" ? "active" : "done"}`}>
          <span className="boundary-step-num">1</span> Farm details &amp; GPS map
        </span>
        <span className={`boundary-step ${step === "review" ? "active" : ""}`}>
          <span className="boundary-step-num">2</span> Review &amp; save
        </span>
        <span className="boundary-step">
          <span className="boundary-step-num">3</span> Digital Twin boundary
        </span>
      </div>

      <div className="setup-grid">
        <Card
          title={boundary ? "Update farm GPS boundary" : "Add farm GPS boundary"}
          subtitle="Search real places on the labeled Geoapify map, draw your field perimeter, or enter surveyed WGS84 coordinates."
        >
          <StatusMessage kind="error" text={validation} />
          {step === "draw" ? (
            <div className="form-stack">
              <TextField label="Farm name" value={farmName} onChange={setFarmName}
                placeholder="e.g. Green Valley Farm" required />
              <TextField label="Farm Utara Number (7/12 or Land Record Number)" value={utara} onChange={setUtara}
                placeholder="7/12 or land record number (optional)" />

              <div>
                <h4 style={{ marginBottom: 10 }}>Interactive labeled map</h4>
                <BoundaryMapPicker points={points} onChange={setPoints}
                  existingBoundary={boundary?.boundary ?? []}
                  zones={zones} sensorPositions={positions} robots={robots} farms={farms} />
              </div>

              <CoordEditor points={points} onChange={setPoints} />
              <TextField label="Change reason (optional)" value={reason} onChange={setReason}
                placeholder="Reason for this boundary revision" />
              <div className="row-actions desktop-only-action">
                <button type="button" className="btn primary" onClick={goReview} disabled={!valid || !farmName.trim()}>
                  Review boundary →
                </button>
                {area !== null && <span className="muted small">Calculated area: {areaParts.hectares} · {areaParts.acres}</span>}
              </div>
              <div className="boundary-confirm-bar">
                <button type="button" className="btn primary" onClick={goReview} disabled={!valid || !farmName.trim()}>
                  Review boundary →
                </button>
                {area !== null && <span className="muted small">Area: {areaParts.hectares} · {areaParts.acres}</span>}
              </div>
            </div>
          ) : (
            <form onSubmit={submit} className="form-stack">
              <div className="review-summary">
                <div><span>Farm name</span><b>{farmName.trim()}</b></div>
                <div><span>Farm Utara Number (7/12 or Land Record Number)</span><b>{utara.trim() || "—"}</b></div>
                <div><span>Boundary vertices</span><b>{points.length}</b></div>
                <div><span>Computed area</span><b>{area !== null ? `${areaParts.hectares} · ${areaParts.acres} (${areaParts.sqm})` : "—"}</b></div>
                {reason.trim() && <div><span>Change reason</span><b>{reason.trim()}</b></div>}
              </div>
              <div className="table-wrap">
                <table className="data-table">
                  <thead><tr><th>#</th><th>Latitude</th><th>Longitude</th></tr></thead>
                  <tbody>{points.map((p, i) => (
                    <tr key={i}><td className="mono">{i + 1}</td><td className="mono">{p.latitude.toFixed(7)}</td><td className="mono">{p.longitude.toFixed(7)}</td></tr>
                  ))}</tbody>
                </table>
              </div>
              <p className="muted small">
                Saving writes these exact boundary vertices. The Digital Twin 2D map and 3D scene render this same geometry with no resampling or synthetic points.
              </p>
              <div className="row-actions">
                <button type="submit" className="btn primary">
                  {boundary ? "Save new revision" : "Create farm boundary"}
                </button>
                <button type="button" className="btn outline" onClick={() => { setValidation(""); setStep("draw"); }}>← Back to edit</button>
                {onGoTwin && <button type="button" className="btn ghost small" onClick={onGoTwin}>View in Digital Twin →</button>}
              </div>
            </form>
          )}
        </Card>

        <div className="detail-stack">
          <Card title="Current boundary" subtitle="Saved farm boundary record">
            {!boundary ? <EmptyState icon="📐" title="No boundary registered" message="A verified boundary unlocks zones, sensor placement and the digital twin." /> : (
              <>
                <div className="kv-compact">
                  <div><span className="muted">Name</span><b>{boundary.farm_name}</b></div>
                  <div><span className="muted">Utara number</span><b>{boundary.utara_number || "—"}</b></div>
                  <div><span className="muted">Status</span><Badge value={boundary.status} /></div>
                  <div><span className="muted">Area</span><b>{fmtVal(boundary.area_acres, "acres")}</b></div>
                  <div><span className="muted">Revision</span><b>{boundary.revision}</b></div>
                  <div><span className="muted">Vertices</span><b>{boundary.boundary.length}</b></div>
                  <div><span className="muted">Updated</span><b>{fmtTime(boundary.updated_at)}</b></div>
                </div>
                {boundary.status !== "verified" && (
                  <form className="form-inline" onSubmit={(e) => {
                    e.preventDefault();
                    void run(async () => {
                    const res = await api.verifyBoundary(password);
                    onBoundarySaved?.();
                    return res;
                  }, "Boundary verified.");
                  }}>
                    <TextField label="Current password (to verify)" type="password" value={password} onChange={setPassword} required autoComplete="current-password" />
                    <button type="submit" className="btn primary">Verify boundary</button>
                  </form>
                )}
                <div className="row-actions" style={{ marginTop: 12 }}>
                  {onGoTwin && <button type="button" className="btn outline small" onClick={onGoTwin}>Open Digital Twin</button>}
                  <button type="button" className="btn danger small" onClick={() => {
                    if (window.confirm("Remove the farm boundary? Existing zones and positions may be affected.")) {
                      void run(async () => {
                        const res = await api.deleteBoundary();
                        onBoundarySaved?.();
                        return res;
                      }, "Farm boundary removed.");
                    }
                  }}>Remove boundary</button>
                </div>
              </>
            )}
          </Card>
          <Card title="How coordinates work">
            <p className="muted small">
              Use the labeled Geoapify map to search real villages/streets and click or tap four or more corners of your field, or type exact surveyed coordinates in decimal degrees (WGS84).
              The backend computes area using cos(mean latitude) scaling and validates that the polygon is valid.
              The 2D and 3D twin views render only this real geometry.
            </p>
          </Card>
        </div>
      </div>
    </div>
  );
}

function ZonesPanel({ zones, run }: { zones: FarmZone[]; run: RunFn }) {
  const [name, setName] = useState("");
  const [zoneType, setZoneType] = useState("crop");
  const [crop, setCrop] = useState("");
  const [points, setPoints] = useState<CoordinatePoint[]>(FOUR_POINTS);

  async function submit(e: FormEvent) {
    e.preventDefault();
    const created = await run(() => api.createZone({
      name, boundary: points, zone_type: zoneType || null, crop: crop || null,
    }), "Zone created.");
    if (created) { setName(""); setCrop(""); setPoints(FOUR_POINTS()); }
  }

  return (
    <div className="setup-grid">
      <Card title="Add farm zone" subtitle="Define a sub-plot inside your registered boundary.">
        <form onSubmit={submit} className="form-stack">
          <TextField label="Zone name" value={name} onChange={setName} placeholder="e.g. North Plot" required />
          <div className="form-row">
            <TextField label="Zone type" value={zoneType} onChange={setZoneType} placeholder="crop, greenhouse, orchard…" />
            <TextField label="Crop" value={crop} onChange={setCrop} placeholder="e.g. Tomato" />
          </div>
          <CoordEditor points={points} onChange={setPoints} />
          <button type="submit" className="btn primary" disabled={points.length < 4}>Create zone</button>
        </form>
      </Card>
      <Card title="Registered zones" subtitle={`${zones.length} total`}>
        {zones.length === 0
          ? <EmptyState icon="▱" title="No zones defined" message="Zones group sensors and irrigation schedules by plot." />
          : <div className="entity-list">{zones.map((z) => (
              <div key={z.zone_id} className="entity-row">
                <div>
                  <b>{z.name}</b> <Badge value={z.status} />
                  <div className="muted small">{pretty(z.zone_type)} · {z.crop || "No crop"} · {fmtVal(z.area_acres, "acres")} · {z.boundary.length} vertices</div>
                </div>
                {z.status === "active" && (
                  <button type="button" className="btn ghost small" onClick={() => {
                    if (window.confirm(`Deactivate zone "${z.name}"?`)) void run(() => api.deleteZone(z.zone_id), "Zone deactivated.");
                  }}>Deactivate</button>
                )}
              </div>
            ))}</div>}
      </Card>
    </div>
  );
}

function DevicesPanel({
  robots, devices, positions, zones, run,
}: {
  robots: GenericRecord[]; devices: GenericRecord[]; positions: SensorPosition[]; zones: FarmZone[]; run: RunFn;
}) {
  const [robotName, setRobotName] = useState("");
  const [robotModel, setRobotModel] = useState("");
  const [deviceName, setDeviceName] = useState("");
  const [deviceType, setDeviceType] = useState("rover");
  const [firmware, setFirmware] = useState("");
  const [robotUid, setRobotUid] = useState("");
  const [password, setPassword] = useState("");
  const [secret, setSecret] = useState<{ label: string; value: string } | null>(null);

  const [posDevice, setPosDevice] = useState("");
  const [lat, setLat] = useState("");
  const [lon, setLon] = useState("");
  const [accuracy, setAccuracy] = useState("");
  const [posZone, setPosZone] = useState("");
  const [posPassword, setPosPassword] = useState("");
  const [verifyPos, setVerifyPos] = useState(false);

  const deviceOptions = devices.map((d) => ({ value: String(d.device_id), label: `${d.name ?? d.device_id} (${d.device_id})` }));

  return (
    <div className="setup-grid">
      <div className="detail-stack">
        <Card title="Register robot" subtitle="Requires your current account password">
          <form className="form-stack" onSubmit={async (e) => {
            e.preventDefault();
            await run(() => api.createRobot({ name: robotName, model: robotModel || undefined, current_password: password }), "Robot registered.");
            setRobotName(""); setRobotModel("");
          }}>
            <TextField label="Robot name" value={robotName} onChange={setRobotName} required />
            <TextField label="Model (optional)" value={robotModel} onChange={setRobotModel} />
            <TextField label="Current password" type="password" value={password} onChange={setPassword} required autoComplete="current-password" />
            <button type="submit" className="btn primary">Register robot</button>
          </form>
        </Card>

        <Card title="Register device (ESP32)" subtitle="One-time device secret is shown only on creation">
          <form className="form-stack" onSubmit={async (e) => {
            e.preventDefault();
            const res = await run(() => api.createDevice({
              name: deviceName, device_type: deviceType as "rover" | "simulator",
              robot_uid: robotUid || undefined, firmware_version: firmware || undefined,
              current_password: password,
            }), "Device registered.");
            if (res && typeof res === "object" && "device_secret" in res) {
              const newSecret = String((res as GenericRecord).device_secret);
              const newId = String((res as GenericRecord).device_id ?? "");
              if (newId) saveDeviceSecret(newId, newSecret);
              setSecret({ label: String((res as GenericRecord).name ?? deviceName), value: newSecret });
            }
            setDeviceName(""); setFirmware("");
          }}>
            <TextField label="Device name" value={deviceName} onChange={setDeviceName} required />
            <div className="form-row">
              <SelectField label="Device type" value={deviceType} onChange={setDeviceType}
                options={[{ value: "rover", label: "Rover" }, { value: "simulator", label: "Simulator" }]} />
              <TextField label="Firmware version" value={firmware} onChange={setFirmware} placeholder="1.0.0" />
            </div>
            <SelectField label="Associated robot" value={robotUid} onChange={setRobotUid}
              options={[{ value: "", label: "None" }, ...robots.map((r) => ({ value: String(r.robot_uid), label: `${r.name} (${r.robot_uid})` }))]} />
            <TextField label="Current password" type="password" value={password} onChange={setPassword} required autoComplete="current-password" />
            <button type="submit" className="btn primary">Register device</button>
          </form>
          {secret && (
            <div className="secret-box">
              <b>One-time secret for {secret.label}</b>
              <p className="small muted">Copy this into your device firmware now. It will not be shown again.</p>
              <code>{secret.value}</code>
              <button type="button" className="btn ghost small" onClick={() => setSecret(null)}>Dismiss</button>
            </div>
          )}
        </Card>

        <Card title="Set sensor position" subtitle="Place a registered device on the real farm map">
          <form className="form-stack" onSubmit={async (e) => {
            e.preventDefault();
            await run(() => api.upsertSensorPosition(posDevice, {
              latitude: Number(lat), longitude: Number(lon),
              accuracy_meters: accuracy ? Number(accuracy) : null,
              farm_zone_id: posZone ? Number(posZone) : null,
              verify: verifyPos,
              current_password: verifyPos ? posPassword : null,
            }), "Sensor position saved.");
          }}>
            <SelectField label="Device" value={posDevice} onChange={setPosDevice} required
              options={[{ value: "", label: "Select a device…" }, ...deviceOptions]} />
            <div className="form-row">
              <TextField label="Latitude" type="number" step="any" value={lat} onChange={setLat} min={-90} max={90} required />
              <TextField label="Longitude" type="number" step="any" value={lon} onChange={setLon} min={-180} max={180} required />
            </div>
            <div className="form-row">
              <TextField label="GPS accuracy (m)" type="number" step="any" value={accuracy} onChange={setAccuracy} min={0} />
              <SelectField label="Zone (optional)" value={posZone} onChange={setPosZone}
                options={[{ value: "", label: "No zone" }, ...zones.map((z) => ({ value: String(z.zone_id), label: z.name }))]} />
            </div>
            <label className="check-row"><input type="checkbox" checked={verifyPos} onChange={(e) => setVerifyPos(e.target.checked)} /> Verify position immediately</label>
            {verifyPos && <TextField label="Current password" type="password" value={posPassword} onChange={setPosPassword} required autoComplete="current-password" />}
            <button type="submit" className="btn primary" disabled={!posDevice}>Save position</button>
          </form>
        </Card>
      </div>

      <div className="detail-stack">
        <Card title="Registered robots" subtitle={`${robots.length} total`}>
          {robots.length === 0 ? <EmptyState icon="🤖" title="No robots" message="Register a robot to link devices and movement commands." /> :
            <JsonTable rows={robots} />}
        </Card>
        <Card title="Registered devices" subtitle={`${devices.length} total`}>
          {devices.length === 0 ? <EmptyState icon="📡" title="No devices" message="Register an ESP32 device to ingest telemetry." /> :
            <JsonTable rows={devices} />}
        </Card>
        <Card title="Sensor positions" subtitle={`${positions.length} georeferenced`}>
          {positions.length === 0 ? <EmptyState icon="📍" title="No sensor positions" message="Place registered devices on the farm to show them in the twin." /> :
            <div className="entity-list">{positions.map((p) => (
              <div key={p.device_id} className="entity-row">
                <div><b>{p.device_id}</b> <Badge value={p.status} />
                  <div className="muted small">{fmtVal(p.latitude)}, {fmtVal(p.longitude)} · zone {p.farm_zone_id ?? "none"}</div>
                </div>
              </div>
            ))}</div>}
        </Card>
      </div>
    </div>
  );
}

function TelemetryPanel({ zones, run }: { zones: FarmZone[]; run: RunFn }) {
  const dauth = useDeviceAuth();
  const { deviceId, secret: deviceSecret } = dauth;
  const [subTab, setSubTab] = useState("soil");
  const [msgId, setMsgId] = useState(newMessageId());
  const [ts, setTs] = useState(nowIso());
  const [source, setSource] = useState("measured");
  const [moisture, setMoisture] = useState("");
  const [ph, setPh] = useState("");
  const [temp, setTemp] = useState("");
  const [humidity, setHumidity] = useState("");
  const [rain, setRain] = useState("dry");
  const [lat, setLat] = useState("");
  const [lon, setLon] = useState("");
  const [accuracy, setAccuracy] = useState("");
  const [heading, setHeading] = useState("");
  const [fixQuality, setFixQuality] = useState("3d");
  const [tankLevel, setTankLevel] = useState("");
  const [flowRate, setFlowRate] = useState("");
  const [battery, setBattery] = useState("");
  const [solarV, setSolarV] = useState("");
  const [action, setAction] = useState("start");
  const [duration, setDuration] = useState("300");
  const [zoneId, setZoneId] = useState("");
  const [moveAction, setMoveAction] = useState("forward");
  const [speed, setSpeed] = useState("30");
  const [moveDuration, setMoveDuration] = useState("5");

  const zoneOptions = [{ value: "", label: "No zone" }, ...zones.map((z) => ({ value: String(z.zone_id), label: z.name }))];

  function resetMsg() { setMsgId(newMessageId()); setTs(nowIso()); }

  async function submit(e: FormEvent) {
    e.preventDefault();
    const auth: DeviceAuth | null = ["heartbeat", "soil", "environment", "location", "movement"].includes(subTab)
      ? dauth.auth()
      : null;
    if (!deviceId || (["heartbeat", "soil", "environment", "location", "movement"].includes(subTab) && !auth)) return;
    const base = { schema_version: "1", msg_id: msgId, ts };
    const num = (s: string) => s === "" ? null : Number(s);
    let task: Promise<unknown>;
    let ok = "Telemetry accepted.";
    switch (subTab) {
      case "heartbeat":
        task = api.heartbeat(deviceId, auth!.deviceSecret, { message_id: msgId, device_timestamp: ts });
        ok = "Heartbeat accepted."; break;
      case "soil":
        task = api.ingestSoil(deviceId, auth!.deviceSecret, { ...base, soil_moisture_percent: num(moisture), soil_ph: num(ph) });
        ok = "Soil telemetry ingested."; break;
      case "environment":
        task = api.ingestEnvironment(deviceId, auth!.deviceSecret, { ...base, temperature_c: num(temp), humidity_percent: num(humidity), rain_status: rain });
        ok = "Environment telemetry ingested."; break;
      case "location":
        task = api.ingestLocation(deviceId, auth!.deviceSecret, {
          ...base, latitude: Number(lat), longitude: Number(lon),
          accuracy_meters: num(accuracy), heading_degrees: num(heading), fix_quality: fixQuality,
        });
        ok = "GPS location ingested — twin updated."; break;
      case "water_tank":
        task = api.ingestTankReading(deviceId, { message_id: msgId, recorded_at: ts, source, tank_level_percent: Number(tankLevel) });
        ok = "Tank reading ingested."; break;
      case "water_flow":
        task = api.ingestFlowReading(deviceId, { message_id: msgId, recorded_at: ts, source, flow_rate_lpm: Number(flowRate) });
        ok = "Flow reading ingested."; break;
      case "power":
        task = api.ingestPowerReading(deviceId, {
          message_id: msgId, recorded_at: ts, source,
          battery_percent: num(battery), solar_voltage: num(solarV),
        });
        ok = "Power reading ingested."; break;
      case "irrigation":
        task = api.createIrrigationEvent(deviceId, {
          action, mode: "manual", duration_seconds: action === "start" ? Number(duration) : null,
          farm_zone_id: zoneId ? Number(zoneId) : null,
        });
        ok = "Irrigation event recorded."; break;
      case "movement":
        task = api.submitMovementCommand(deviceId, auth!.deviceSecret, {
          action: moveAction, speed_percent: Number(speed), duration_seconds: Number(moveDuration),
          request_id: msgId,
        });
        ok = "Movement command submitted."; break;
      default:
        return;
    }
    const res = await run(() => task, ok);
    if (res) resetMsg();
  }

  return (
    <div className="setup-grid">
      <Card title="Ingest real telemetry" subtitle="All payloads follow the backend soil, environment, GPS, movement, irrigation, water, and power schemas.">
        <form className="form-stack" onSubmit={submit}>
          <DeviceAuthFields {...dauth} />
          <div className="tabs compact">
            {([
              ["soil", "Soil"], ["environment", "Environment"], ["location", "GPS"],
              ["heartbeat", "Heartbeat"], ["water_tank", "Tank"], ["water_flow", "Flow"],
              ["power", "Power"], ["irrigation", "Irrigation"], ["movement", "Movement"],
            ] as Array<[string, string]>).map(([k, label]) => (
              <button key={k} type="button" className={subTab === k ? "active" : ""} onClick={() => setSubTab(k)}>{label}</button>
            ))}
          </div>

          {(subTab !== "irrigation" && subTab !== "movement") && (
            <div className="form-row">
              <TextField label={subTab === "heartbeat" ? "Message ID" : "Message ID (msg_id)"} value={msgId} onChange={setMsgId} required hint="8–64 chars: A-Z a-z 0-9 _ . : -" />
              <TextField label="Timestamp (UTC ISO)" value={ts} onChange={setTs} required />
            </div>
          )}
          {["soil", "environment", "location", "water_tank", "water_flow", "power"].includes(subTab) && (
            <SelectField label="Source" value={source} onChange={setSource}
              options={[{ value: "measured", label: "measured (real hardware)" }, { value: "simulated", label: "simulated (explicit)" }]} />
          )}

          {subTab === "soil" && <div className="form-row">
            <TextField label="Soil moisture (%)" type="number" step="any" min={0} max={100} value={moisture} onChange={setMoisture} />
            <TextField label="Soil pH" type="number" step="any" min={0} max={14} value={ph} onChange={setPh} />
          </div>}
          {subTab === "environment" && <div className="form-row">
            <TextField label="Temperature (°C)" type="number" step="any" value={temp} onChange={setTemp} />
            <TextField label="Humidity (%)" type="number" step="any" min={0} max={100} value={humidity} onChange={setHumidity} />
            <SelectField label="Rain status" value={rain} onChange={setRain} options={[{ value: "dry", label: "Dry" }, { value: "rain", label: "Rain" }]} />
          </div>}
          {subTab === "location" && <>
            <div className="form-row">
              <TextField label="Latitude" type="number" step="any" min={-90} max={90} value={lat} onChange={setLat} required />
              <TextField label="Longitude" type="number" step="any" min={-180} max={180} value={lon} onChange={setLon} required />
            </div>
            <div className="form-row">
              <TextField label="Accuracy (m)" type="number" step="any" min={0} value={accuracy} onChange={setAccuracy} />
              <TextField label="Heading (degrees)" type="number" step="any" min={0} max={360} value={heading} onChange={setHeading} />
              <SelectField label="Fix quality" value={fixQuality} onChange={setFixQuality}
                options={["none", "2d", "3d", "dgps", "rtk", "unknown"].map((v) => ({ value: v, label: v }))} />
            </div>
          </>}
          {subTab === "water_tank" && <TextField label="Tank level (%)" type="number" step="any" min={0} max={100} value={tankLevel} onChange={setTankLevel} required />}
          {subTab === "water_flow" && <TextField label="Flow rate (L/min)" type="number" step="any" min={0} value={flowRate} onChange={setFlowRate} required />}
          {subTab === "power" && <div className="form-row">
            <TextField label="Battery (%)" type="number" step="any" min={0} max={100} value={battery} onChange={setBattery} />
            <TextField label="Solar voltage (V)" type="number" step="any" min={0} value={solarV} onChange={setSolarV} />
          </div>}
          {subTab === "irrigation" && <div className="form-row">
            <SelectField label="Action" value={action} onChange={setAction}
              options={["start", "stop", "auto_start", "auto_stop"].map((v) => ({ value: v, label: v }))} />
            <TextField label="Duration (seconds)" type="number" min={1} max={3600} value={duration} onChange={setDuration} />
            <SelectField label="Zone" value={zoneId} onChange={setZoneId} options={zoneOptions} />
          </div>}
          {subTab === "movement" && <>
            <div className="form-row">
              <SelectField label="Action" value={moveAction} onChange={setMoveAction}
                options={["forward", "backward", "left", "right"].map((v) => ({ value: v, label: v }))} />
              <TextField label="Speed (%)" type="number" min={1} max={100} value={speed} onChange={setSpeed} required />
              <TextField label="Duration (seconds)" type="number" min={1} value={moveDuration} onChange={setMoveDuration} required />
            </div>
            <div className="row-actions">
              <button type="button" className="btn ghost small" disabled={!dauth.auth()} onClick={() => {
                const a = dauth.auth(); if (a) void run(() => api.movementStop(a.deviceId, a.deviceSecret, {}), "Movement stop requested.");
              }}>Stop movement</button>
              <button type="button" className="btn danger small" onClick={() => void run(() => api.emergencyStop(deviceId), "Emergency stop activated.")}>Emergency stop</button>
              <button type="button" className="btn ghost small" onClick={() => {
                const pw = window.prompt("Current account password to reset emergency stop", "");
                if (pw === null) return;
                void run(() => api.emergencyStopReset(deviceId, pw), "Emergency stop reset.");
              }}>Reset E-Stop</button>
            </div>
          </>}

          <div className="row-actions">
            <button type="submit" className="btn primary" disabled={!deviceId}>Submit {subTab.replace("_", " ")}</button>
            <button type="button" className="btn ghost small" onClick={resetMsg}>New message ID</button>
          </div>
        </form>
      </Card>
      <Card title="Payload guidance">
        <p className="muted small">
          Telemetry is accepted only for registered devices and is scoped by your permissions.
          GPS location updates immediately propagate to the digital twin via the live event stream.
          Set source to <code>measured</code> for data from real hardware; <code>simulated</code> is explicitly labeled as such.
        </p>
        <p className="muted small">
          Movement commands require movement control permissions. The Digital Twin is read-only by design.
        </p>
      </Card>
    </div>
  );
}
