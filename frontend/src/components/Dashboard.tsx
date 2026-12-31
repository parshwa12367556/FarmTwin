import { useEffect, useState } from "react";
import { api } from "../api";
import type {
  AlertsOverview, DashboardSummary, DeviceOverviewItem, EnvironmentOverview,
  FarmBoundary, FarmOverview, LocationOverview, RobotOverviewItem, SoilOverview,
} from "../types";
import { asArray, fmtAgo, fmtTime, fmtVal, pretty } from "../utils";
import { featureLabel } from "../featureNames";
import { Badge, Card, EmptyState, ErrorBanner, JsonTable, Loading, StatTile } from "./ui";

interface Props {
  onGoSetup: () => void;
  onGoTwin: () => void;
}

export function Dashboard({ onGoSetup, onGoTwin }: Props) {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [farms, setFarms] = useState<FarmOverview | null>(null);
  const [robots, setRobots] = useState<RobotOverviewItem[]>([]);
  const [devices, setDevices] = useState<DeviceOverviewItem[]>([]);
  const [soil, setSoil] = useState<SoilOverview | null>(null);
  const [env, setEnv] = useState<EnvironmentOverview | null>(null);
  const [location, setLocation] = useState<LocationOverview | null>(null);
  const [boundary, setBoundary] = useState<FarmBoundary | null>(null);
  const [alerts, setAlerts] = useState<AlertsOverview | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    setError("");
    const results = await Promise.allSettled([
      api.summary(), api.farmOverview(), api.robotOverview(), api.deviceOverview(),
      api.soilOverview(), api.envOverview(), api.locationOverview(), api.alertsOverview(),
      api.farmBoundary(),
    ]);
    const [s, f, r, d, so, e, l, a, b] = results;
    if (s.status === "fulfilled") setSummary(s.value); else setError(s.reason instanceof Error ? s.reason.message : "Failed to load summary");
    if (f.status === "fulfilled") setFarms(f.value);
    if (r.status === "fulfilled") setRobots(asArray(r.value));
    if (d.status === "fulfilled") setDevices(asArray(d.value));
    if (so.status === "fulfilled") setSoil(so.value);
    if (e.status === "fulfilled") setEnv(e.value);
    if (l.status === "fulfilled") setLocation(l.value);
    if (a.status === "fulfilled") setAlerts(a.value);
    if (b.status === "fulfilled") setBoundary(b.value);
    setLoading(false);
  }

  useEffect(() => { void load(); }, []);

  const counts = summary?.counts ?? {};
  const farmRows = asArray(farms?.farms as Record<string, unknown>[]);
  const boundaryRows: Record<string, unknown>[] = boundary
    ? [{
        farm_name: boundary.farm_name,
        status: boundary.status,
        area_acres: boundary.area_acres,
        revision: boundary.revision,
        vertices: boundary.boundary.length,
        updated_at: boundary.updated_at,
      }]
    : [];

  return (
    <div className="dashboard-view">
      <div className="page-head">
        <div>
          <h1>Farm Dashboard</h1>
          <p className="muted">Live overview of your farms, robots, sensors, and alerts.</p>
        </div>
        <div className="head-controls">
          <span className="muted small">{summary ? `Generated ${fmtTime(summary.generated_at)}` : ""}</span>
          <button type="button" className="btn ghost" onClick={() => void load()}>Refresh</button>
          <button type="button" className="btn primary" onClick={onGoTwin}>Open 3D Twin</button>
        </div>
      </div>

      <ErrorBanner message={error} onRetry={() => void load()} />
      {loading && <Loading label="Loading dashboard…" />}

      {summary && (
        <>
          <div className="stat-grid">
            <StatTile label="Farms" value={boundary ? 1 : (counts.farms ?? 0)} hint={boundary ? "Registered boundary" : "No boundary"} />
            <StatTile label="Robots" value={counts.robots ?? robots.length} />
            <StatTile label="Devices" value={counts.devices ?? devices.length} />
            <StatTile label="Active alerts" value={counts.active_alerts ?? alerts?.active_alerts ?? 0}
              tone={Number(counts.active_alerts ?? 0) > 0 ? "fault" : "available"} />
          </div>

          <div className="dashboard-grid">
            <Card title="Data sources" subtitle="Live availability of connected farm services">
              <div className="chip-grid">
                {summary.data_sources.map((ds) => (
                  <span key={ds.module} className="module-chip" title={ds.reason || undefined}>
                    <b>{featureLabel(ds.module)}</b> <Badge value={ds.status} />
                  </span>
                ))}
              </div>
            </Card>

            <Card title="Counts breakdown" subtitle="Exact counts from the backend summary">
              <div className="kv-compact">
                {Object.entries(counts).map(([k, v]) => (
                  <div key={k}><span className="muted">{pretty(k)}</span><b>{fmtVal(v)}</b></div>
                ))}
              </div>
            </Card>

            <Card title="Farm registry" subtitle="Registered boundaries and geometry">
              {farmRows.length === 0 && boundaryRows.length === 0
                ? <EmptyState icon="🚜" title="No farm boundaries yet" message="Register your farm boundary in Setup to activate the 3D twin, map, and telemetry views."
                    action={<button type="button" className="btn primary" onClick={onGoSetup}>Set up farm</button>} />
                : <JsonTable rows={farmRows.length ? farmRows : boundaryRows} />}
            </Card>

            <Card title="Robots" subtitle="Registered robots and online state">
              {robots.length === 0
                ? <EmptyState icon="🤖" title="No robots registered" message="Add a robot in Setup using your administrator password." />
                : <JsonTable rows={robots as unknown as Record<string, unknown>[]} />}
            </Card>

            <Card title="Devices" subtitle="ESP32 / simulator registrations and heartbeats">
              {devices.length === 0
                ? <EmptyState icon="📡" title="No devices registered" message="Register a device in Setup to receive soil, environment and GPS telemetry." />
                : <JsonTable rows={devices as unknown as Record<string, unknown>[]} />}
            </Card>

            <Card title="Latest soil readings" subtitle={`${soil?.total ?? 0} readings · ${pretty(soil?.integration?.status as string | undefined)}`}>
              {!soil?.latest_readings.length
                ? <EmptyState icon="💧" title="No soil telemetry" message="Ingest real soil telemetry via Setup → Telemetry ingestion." />
                : <JsonTable rows={soil.latest_readings as unknown as Record<string, unknown>[]} />}
            </Card>

            <Card title="Latest environment readings" subtitle={`${env?.total ?? 0} readings · ${pretty(env?.integration?.status as string | undefined)}`}>
              {!env?.latest_readings.length
                ? <EmptyState icon="🌤️" title="No environment telemetry" message="Ingest temperature, humidity and rain status from your ESP32." />
                : <JsonTable rows={env.latest_readings as unknown as Record<string, unknown>[]} />}
            </Card>

            <Card title="Location & alerts" subtitle="Farm boundary status and active alerts">
              <div className="kv-compact">
                <div><span className="muted">Boundary</span><b>{location?.farm_boundary_available ? `${location.farm_name ?? "Registered"} (${fmtVal(location.farm_area_acres, "acres")})` : "Not registered"}</b></div>
                <div><span className="muted">Zones</span><b>{fmtVal(location?.zone_count)}</b></div>
                <div><span className="muted">Sensor positions</span><b>{fmtVal(location?.sensor_count)}</b></div>
                <div><span className="muted">Active alerts</span><b>{fmtVal(alerts?.active_alerts)}</b></div>
                <div><span className="muted">Critical warnings</span><b>{fmtVal(alerts?.critical_warnings)}</b></div>
                <div><span className="muted">Last location</span><b>{fmtAgo(location?.latest_robot_location?.received_at as string | null | undefined)}</b></div>
              </div>
              {alerts && alerts.items.length > 0 && <JsonTable rows={alerts.items as unknown as Record<string, unknown>[]} />}
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
