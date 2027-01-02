import { useEffect, useState } from "react";
import { api } from "../api";
import type {
  AlertsOverview, DashboardSummary, DeviceOverviewItem, EnvironmentOverview,
  FarmBoundary, FarmOverview, LocationOverview, OverviewIntegration, RobotOverviewItem, SoilOverview, TwinFarmSummary, TwinState, UserProfile,
} from "../types";
import { asArray, fmtAgo, fmtTime, fmtVal, pretty } from "../utils";
import { Badge, Card, EmptyState, ErrorBanner, JsonTable, Loading } from "./ui";
import { Icon } from "./icons";
import { featureLabel } from "../featureNames";
import { FarmMap } from "./FarmMap";

interface Props {
  onGoSetup: () => void;
  onGoTwin: () => void;
  user?: UserProfile | null;
  selectedFarm?: TwinFarmSummary | null;
}

function greeting(): string {
  const h = new Date().getHours();
  if (h < 12) return "Good morning";
  if (h < 17) return "Good afternoon";
  return "Good evening";
}

function MetricCard({ icon, label, value, unit, hint, status, tone, onClick, unavailable }: {
  icon: string; label: string; value: unknown; unit?: string; hint?: string; status?: string; tone?: string; onClick?: () => void; unavailable?: string;
}) {
  const content = (
    <>
      <div className="metric-top">
        <span className="metric-icon" aria-hidden="true"><Icon name={icon} size={18} /></span>
        {status ? <Badge value={status} /> : <span className="metric-status muted small">{unavailable ? "Unavailable" : ""}</span>}
      </div>
      <div className="metric-label">{label}</div>
      {unavailable ? <div className="metric-empty">{unavailable}</div> : <div className="metric-value">{fmtVal(value, unit)}</div>}
      {hint && <div className="metric-hint">{hint}</div>}
    </>
  );
  return onClick ? <button type="button" className={`metric-card metric-link tone-${tone || "neutral"}`} onClick={onClick}>{content}</button>
    : <div className={`metric-card tone-${tone || "neutral"}`}>{content}</div>;
}

export function Dashboard({ onGoSetup, onGoTwin, user, selectedFarm }: Props) {
  const selectedFarmId = selectedFarm?.farm_id ?? null;
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [farms, setFarms] = useState<FarmOverview | null>(null);
  const [robots, setRobots] = useState<RobotOverviewItem[]>([]);
  const [devices, setDevices] = useState<DeviceOverviewItem[]>([]);
  const [soil, setSoil] = useState<SoilOverview | null>(null);
  const [env, setEnv] = useState<EnvironmentOverview | null>(null);
  const [water, setWater] = useState<OverviewIntegration | null>(null);
  const [power, setPower] = useState<OverviewIntegration | null>(null);
  const [location, setLocation] = useState<LocationOverview | null>(null);
  const [boundary, setBoundary] = useState<FarmBoundary | null>(null);
  const [alerts, setAlerts] = useState<AlertsOverview | null>(null);
  const [recent, setRecent] = useState<Record<string, unknown>[]>([]);
  const [twinState, setTwinState] = useState<TwinState | null>(null);
  const [mapFarmId, setMapFarmId] = useState<number | null>(null);
  const [mapLoading, setMapLoading] = useState(false);
  const [mapError, setMapError] = useState("");
  const [mapReload, setMapReload] = useState(0);
  const [error, setError] = useState("");
  const [waterError, setWaterError] = useState("");
  const [powerError, setPowerError] = useState("");
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    setError("");
    setWaterError("");
    setPowerError("");
    const results = await Promise.allSettled([
      api.summary(), api.farmOverview(), api.robotOverview(), api.deviceOverview(),
      api.soilOverview(), api.envOverview(), api.locationOverview(), api.alertsOverview(),
      api.farmBoundary(), api.recentActivities(8), api.waterOverview(), api.powerOverview(),
    ]);
    const [s, f, r, d, so, e, l, a, b, act, w, p] = results;
    if (s.status === "fulfilled") setSummary(s.value); else setError(s.reason instanceof Error ? s.reason.message : "Failed to load summary");
    if (f.status === "fulfilled") setFarms(f.value);
    if (r.status === "fulfilled") setRobots(asArray(r.value));
    if (d.status === "fulfilled") setDevices(asArray(d.value));
    if (so.status === "fulfilled") setSoil(so.value);
    if (e.status === "fulfilled") setEnv(e.value);
    if (l.status === "fulfilled") setLocation(l.value);
    if (a.status === "fulfilled") setAlerts(a.value);
    if (b.status === "fulfilled") setBoundary(b.value);
    if (act.status === "fulfilled") setRecent(asArray(act.value) as Record<string, unknown>[]);
    if (w.status === "fulfilled") setWater(w.value);
    else {
      setWater(null);
      setWaterError(w.reason instanceof Error ? w.reason.message : "Could not load water overview");
    }
    if (p.status === "fulfilled") setPower(p.value);
    else {
      setPower(null);
      setPowerError(p.reason instanceof Error ? p.reason.message : "Could not load power overview");
    }
    setLoading(false);
  }

  useEffect(() => { void load(); }, []);

  useEffect(() => {
    let active = true;
    if (selectedFarmId === null) {
      setTwinState(null);
      setMapFarmId(null);
      setMapError("");
      setMapLoading(false);
      return () => { active = false; };
    }

    setTwinState(null);
    setMapFarmId(null);
    setMapError("");
    setMapLoading(true);
    api.twinFarmState(selectedFarmId)
      .then((state) => {
        if (!active) return;
        setTwinState(state);
        setMapFarmId(selectedFarmId);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setMapError(err instanceof Error ? err.message : "Could not load the selected farm map");
      })
      .finally(() => {
        if (active) setMapLoading(false);
      });

    return () => { active = false; };
  }, [selectedFarmId, mapReload]);

  const counts = summary?.counts ?? {};
  const farmRows = asArray(farms?.farms as Record<string, unknown>[]);
  const soilLatest = soil?.latest_readings?.[0];
  const envLatest = env?.latest_readings?.[0];
  const waterLevel = water?.tank_level_percent;
  const waterAvailable = water?.water_available_liters;
  const waterFlow = water?.flow_rate_liters_per_minute;
  const hasWaterReading = waterLevel != null || waterAvailable != null || waterFlow != null;
  const batteryPercent = power?.battery_percentage;
  const batteryVoltage = power?.battery_voltage;
  const hasPowerReading = batteryPercent != null || batteryVoltage != null;
  const activeAlerts = Number(counts.active_alerts ?? alerts?.active_alerts ?? 0);
  const critical = Number(counts.critical_warnings ?? alerts?.critical_warnings ?? 0);
  const robotsOnline = robots.filter((r) => r.online === true || String(r.status ?? r.operational_status ?? "").toLowerCase() === "online").length;
  const visibleTwinState = mapFarmId === selectedFarmId ? twinState : null;
  const farmName = selectedFarm?.farm_name ?? (!selectedFarmId ? boundary?.farm_name ?? (farmRows[0]?.name as string | undefined) : undefined) ?? "your farm";
  const farmArea = visibleTwinState?.farm.area_acres ?? selectedFarm?.area_acres
    ?? (!selectedFarmId ? boundary?.area_acres ?? (location?.farm_area_acres as number | null | undefined) : undefined);
  const locationPoint = visibleTwinState?.farm.boundary[0] ?? visibleTwinState?.farm.centroid ?? selectedFarm?.centroid
    ?? (!selectedFarmId && location?.farm_latitude != null
      ? { latitude: Number(location.farm_latitude), longitude: Number(location.farm_longitude) }
      : null);
  const farmLocation = locationPoint
    ? `${locationPoint.latitude.toFixed(5)}, ${locationPoint.longitude.toFixed(5)}`
    : null;
  const farmBoundaryAvailable = visibleTwinState
    ? visibleTwinState.farm.boundary.length >= 3
    : selectedFarmId === null && (boundary?.boundary.length ?? 0) >= 3;
  const cropNames = Array.from(new Set((visibleTwinState?.zones ?? [])
    .map((zone) => zone.crop)
    .filter((crop): crop is string => !!crop)));
  const overviewUpdatedAt = summary?.generated_at ?? null;
  const soilFresh = soilLatest?.freshness_status ?? (soilLatest ? "available" : null);
  const envFresh = envLatest?.freshness_status ?? (envLatest ? "available" : null);

  return (
    <div className="dashboard-view">
      <div className="welcome-hero">
        <div className="welcome-copy">
          <p className="eyebrow">Smart farm workspace</p>
          <h1>{greeting()}{user?.full_name || user?.username ? `, ${user.full_name || user.username}` : ""}.</h1>
          <p className="welcome-sub">Your farm operations at a glance{farmName && farmName !== "your farm" ? ` — ${farmName}` : ""}.</p>
          <div className="welcome-meta">
            <span className="meta-pill"><Icon name="farm" size={14} /> {farmName}</span>
            {farmLocation && <span className="meta-pill"><Icon name="map" size={14} /> {farmLocation}</span>}
            {farmArea != null && <span className="meta-pill"><Icon name="leaf" size={14} /> {fmtVal(farmArea, "acres")}</span>}
            <span className="meta-pill"><Icon name="health" size={14} /> {new Date().toLocaleDateString(undefined, { weekday: "long", year: "numeric", month: "long", day: "numeric" })}</span>
            <span className="meta-pill"><Icon name="chart" size={14} /> Overview updated: {overviewUpdatedAt ? fmtAgo(overviewUpdatedAt) : "not loaded"}</span>
          </div>
        </div>
        <div className="welcome-actions">
          <button type="button" className="btn primary" onClick={onGoSetup}><Icon name="plus" size={15} /> Add Farm</button>
          <button type="button" className="btn secondary" onClick={onGoTwin}><Icon name="twin" size={15} /> Open Digital Twin</button>
          <button type="button" className="btn ghost" onClick={() => void load()}>{loading ? "Refreshing..." : "Refresh"}</button>
        </div>
      </div>

      <ErrorBanner message={[error, waterError, powerError].filter(Boolean).join("; ")} onRetry={() => void load()} />
      {loading && <Loading label="Loading farm overview..." />}

      {summary && (
        <>
          <div className="metric-grid">
            <MetricCard icon="soil" label="Soil Moisture" value={soilLatest?.soil_moisture_percent} unit="%" status={soilFresh || undefined} hint={soilLatest?.recorded_at ? `Updated ${fmtAgo(soilLatest.recorded_at as string)}` : undefined} unavailable={!soilLatest ? "Waiting for sensor integration" : undefined} tone={soilLatest ? "ok" : "warn"} />
            <MetricCard icon="soil" label="Soil pH" value={soilLatest?.soil_ph} status={soilFresh || undefined} hint={soilLatest?.recorded_at ? `Updated ${fmtAgo(soilLatest.recorded_at as string)}` : undefined} unavailable={!soilLatest ? "No soil reading available" : undefined} tone={soilLatest ? "ok" : "warn"} />
            <MetricCard icon="weather" label="Environment" value={envLatest?.temperature_c} unit="°C" status={envFresh || undefined} hint={envLatest ? `Humidity ${fmtVal(envLatest.humidity_percent, "%")} · ${fmtAgo(envLatest.recorded_at as string)}` : undefined} unavailable={!envLatest ? "No environment reading available" : undefined} tone={envLatest ? "aqua" : "warn"} />
            <MetricCard icon="robot" label="Robot Status" value={robots.length ? `${robotsOnline}/${robots.length} online` : undefined} status={robots.length ? (robotsOnline === robots.length ? "online" : robotsOnline > 0 ? "partial" : "offline") : undefined} hint={robots.length ? `${robots.length} registered robot(s)` : undefined} unavailable={!robots.length ? "No robot registered" : undefined} tone={robotsOnline > 0 ? "ok" : "warn"} />
            <MetricCard
              icon="water" label="Water Status"
              value={waterLevel ?? waterAvailable ?? waterFlow}
              unit={waterLevel != null ? "%" : waterAvailable != null ? "L" : waterFlow != null ? "L/min" : undefined}
              unavailable={!hasWaterReading ? "No water reading available" : undefined}
              hint={waterFlow != null && waterLevel != null ? `Flow ${fmtVal(waterFlow, "L/min")}` : undefined}
              tone={hasWaterReading ? "aqua" : "warn"}
            />
            <MetricCard
              icon="power" label="Battery & Solar"
              value={batteryPercent ?? batteryVoltage}
              unit={batteryPercent != null ? "%" : batteryVoltage != null ? "V" : undefined}
              unavailable={!hasPowerReading ? "No power reading available" : undefined}
              hint={power?.solar_charging_status != null ? `Solar charging: ${String(power.solar_charging_status)}` : undefined}
              tone={hasPowerReading ? "ok" : "warn"}
            />
            <MetricCard icon="alert" label="Active Alerts" value={activeAlerts} status={critical > 0 ? "critical" : activeAlerts > 0 ? "warning" : "ok"} hint={critical > 0 ? `${critical} critical` : activeAlerts > 0 ? "Needs review" : "No active alerts"} tone={critical > 0 ? "bad" : activeAlerts > 0 ? "warn" : "ok"} onClick={() => { window.location.hash = "FM13"; }} />
            <MetricCard icon="twin" label="Digital Twin" value={farmBoundaryAvailable ? "Boundary ready" : undefined} status={farmBoundaryAvailable ? "ready" : "setup needed"} hint={visibleTwinState ? `Revision ${visibleTwinState.farm.revision} · ${fmtVal(visibleTwinState.farm.area_acres, "acres")}` : selectedFarm ? "Loading selected farm boundary" : "Register a farm boundary to enable the twin"} unavailable={!farmBoundaryAvailable ? "No saved boundary for this farm" : undefined} tone={farmBoundaryAvailable ? "aqua" : "warn"} onClick={onGoTwin} />
          </div>

          <div className="dashboard-grid">
            <Card title="Farm overview" subtitle="Registered boundary and selected farm context" actions={<button type="button" className="btn ghost small" onClick={onGoSetup}>Open Farm Registration</button>}>
              {selectedFarmId !== null || boundary ? (
                <div className="farm-overview">
                  <div className="farm-overview-map">
                    {mapLoading && <Loading label="Loading selected farm map..." />}
                    {mapError && <ErrorBanner message={mapError} onRetry={() => setMapReload((value) => value + 1)} />}
                    {!mapLoading && !mapError && visibleTwinState && (
                      <>
                        <FarmMap
                          key={selectedFarmId}
                          mode="view"
                          state={visibleTwinState}
                          farms={selectedFarm ? [selectedFarm] : []}
                          selectedFarmId={selectedFarmId}
                          compact
                          className="dashboard-farm-map"
                        />
                        <div className="map-preview-meta">
                          <span>{farmBoundaryAvailable ? "Saved boundary" : "Boundary unavailable"} <Badge value={farmBoundaryAvailable ? visibleTwinState.farm.status : "unavailable"} /></span>
                          <span className="muted small">{visibleTwinState.farm.boundary.length} saved boundary points · state generated {fmtAgo(visibleTwinState.generated_at)}</span>
                          <button type="button" className="btn secondary small" onClick={onGoTwin}>Open Digital Twin</button>
                        </div>
                      </>
                    )}
                    {!mapLoading && !mapError && !visibleTwinState && !selectedFarm && boundary && (
                      <>
                        <FarmMap
                          key={`boundary-${boundary.farm_boundary_id}`}
                          mode="view"
                          existingBoundary={boundary.boundary}
                          compact
                          className="dashboard-farm-map"
                        />
                        <div className="map-preview-meta">
                          <span>Saved boundary <Badge value={boundary.status} /></span>
                          <span className="muted small">{boundary.boundary.length} saved points · updated {fmtAgo(boundary.updated_at)}</span>
                          <button type="button" className="btn secondary small" onClick={onGoTwin}>Open Digital Twin</button>
                        </div>
                      </>
                    )}
                    {!mapLoading && !mapError && !visibleTwinState && (!!selectedFarm || !boundary) && (
                      <EmptyState
                        icon="map"
                        title={selectedFarm ? "Map data is unavailable" : boundary ? "Map data is unavailable" : "Select or register a farm"}
                        message={selectedFarm
                          ? "The selected farm map has not loaded yet. Refresh to try again."
                          : boundary
                            ? "The saved boundary map could not be loaded. Open the Digital Twin to view farm state."
                            : "Choose a registered farm from the header or register a farm boundary to see its real map."}
                        action={selectedFarm || boundary
                          ? <button type="button" className="btn secondary" onClick={() => setMapReload((value) => value + 1)}>Retry map</button>
                          : <button type="button" className="btn primary" onClick={onGoSetup}>Register Farm Boundary</button>}
                      />
                    )}
                  </div>
                  <div className="kv-compact">
                    <div><span className="muted">Farm name</span><b>{visibleTwinState?.farm.farm_name ?? selectedFarm?.farm_name ?? boundary?.farm_name ?? "No farm selected"}</b></div>
                    <div><span className="muted">Utara / 7-12</span><b>{visibleTwinState?.farm.utara_number ?? selectedFarm?.utara_number ?? boundary?.utara_number ?? "Not provided"}</b></div>
                    <div><span className="muted">Area</span><b>{fmtVal(visibleTwinState?.farm.area_acres ?? selectedFarm?.area_acres ?? boundary?.area_acres, "acres")} ({fmtVal(visibleTwinState?.farm.area_sqm ?? selectedFarm?.area_sqm ?? boundary?.area_sqm, "m²")})</b></div>
                    <div><span className="muted">Boundary status</span><Badge value={visibleTwinState?.farm.status ?? selectedFarm?.status ?? boundary?.status ?? "unavailable"} /></div>
                    <div><span className="muted">Revision</span><b>{visibleTwinState?.farm.revision ?? selectedFarm?.revision ?? boundary?.revision ?? "—"}</b></div>
                    <div><span className="muted">Last updated</span><b>{fmtAgo(visibleTwinState?.farm.updated_at ?? selectedFarm?.updated_at ?? boundary?.updated_at ?? null)}</b></div>
                    <div><span className="muted">Saved points</span><b>{visibleTwinState?.farm.boundary.length ?? boundary?.boundary.length ?? 0}</b></div>
                    <div><span className="muted">Crops in zones</span><b>{cropNames.length ? cropNames.join(", ") : "No crop data recorded"}</b></div>
                  </div>
                </div>
              ) : (
                <EmptyState icon="map" title="No farm boundary yet" message="Register your farm boundary to see the real map, area, GPS context, and Digital Twin."
                  action={<button type="button" className="btn primary" onClick={onGoSetup}>Register Farm Boundary</button>} />
              )}
            </Card>

            <Card title="Alerts overview" subtitle="Real alerts from the backend" actions={<button type="button" className="btn ghost small" onClick={() => { window.location.hash = "FM13"; }}>Open alerts</button>}>
              <div className="alert-summary">
                <div className="alert-pill critical"><b>{critical}</b><span>Critical</span></div>
                <div className="alert-pill warning"><b>{activeAlerts}</b><span>Active</span></div>
                <div className="alert-pill info"><b>{alerts?.total ?? 0}</b><span>Total records</span></div>
              </div>
              {alerts?.items?.length ? (
                <div className="entity-list compact-list">
                  {alerts.items.slice(0, 5).map((a, i) => (
                    <div key={i} className="entity-row">
                      <div><b>{String(a.message ?? a.description ?? "Alert")}</b><div className="muted small">{fmtTime(String(a.created_at ?? ""))}</div></div>
                      <Badge value={String(a.severity ?? a.status ?? "")} />
                    </div>
                  ))}
                </div>
              ) : <EmptyState icon="alert" title="No alerts" message="Alerts raised by rules or system events will appear here." />}
            </Card>

            <Card title="Recent farm activity" subtitle="Actual recorded backend activity" >
              {recent.length === 0 ? <EmptyState icon="health" title="No recent activity" message="Real actions such as boundary saves, readings, and commands will appear here." /> : (
                <div className="activity-list">
                  {recent.map((item, i) => (
                    <div key={i} className="activity-item">
                      <span className="activity-dot" aria-hidden="true" />
                      <div className="activity-body">
                        <b>{String(item.title ?? item.action ?? item.event_type ?? item.summary ?? "Activity")}</b>
                        <div className="muted small">{String(item.description ?? item.detail ?? featureLabel(String(item.module ?? "")))}</div>
                      </div>
                      <span className="muted small">{fmtAgo(String(item.created_at ?? item.timestamp ?? item.recorded_at ?? ""))}</span>
                    </div>
                  ))}
                </div>
              )}
            </Card>

            <Card title="Robots & devices" subtitle="Registered equipment and connectivity">
              <div className="split-stats">
                <div className="split-stat"><span className="muted small">Robots</span><b>{robots.length}</b></div>
                <div className="split-stat"><span className="muted small">Devices</span><b>{devices.length}</b></div>
                <div className="split-stat"><span className="muted small">Online robots</span><b>{robotsOnline}</b></div>
              </div>
              {robots.length === 0 && devices.length === 0
                ? <EmptyState icon="robot" title="No equipment registered" message="Register robots and devices when your hardware/backend setup is ready. No fake equipment is shown." />
                : <JsonTable rows={(robots as unknown as Record<string, unknown>[]).slice(0, 4)} empty="No robots registered." />}
            </Card>

            <Card title="Soil & environment" subtitle="Latest real readings">
              <div className="reading-grid">
                <div className="reading-box"><span className="muted small">Soil moisture</span><b>{fmtVal(soilLatest?.soil_moisture_percent, "%")}</b><small className="muted">{soilLatest ? fmtAgo(String(soilLatest.recorded_at ?? "")) : "No data"}</small></div>
                <div className="reading-box"><span className="muted small">Soil pH</span><b>{fmtVal(soilLatest?.soil_ph)}</b><small className="muted">{soilLatest ? fmtAgo(String(soilLatest.recorded_at ?? "")) : "No data"}</small></div>
                <div className="reading-box"><span className="muted small">Temperature</span><b>{fmtVal(envLatest?.temperature_c, "°C")}</b><small className="muted">{envLatest ? fmtAgo(String(envLatest.recorded_at ?? "")) : "No data"}</small></div>
                <div className="reading-box"><span className="muted small">Humidity</span><b>{fmtVal(envLatest?.humidity_percent, "%")}</b><small className="muted">{envLatest ? fmtAgo(String(envLatest.recorded_at ?? "")) : "No data"}</small></div>
              </div>
            </Card>

            <Card title="Quick actions" subtitle="Common farm workflows">
              <div className="quick-actions">
                <button type="button" className="quick-action" onClick={onGoSetup}><Icon name="plus" size={18} /><span>Add / Register Farm</span></button>
                <button type="button" className="quick-action" onClick={() => { window.location.hash = "FM07"; }}><Icon name="map" size={18} /><span>View Farm Map</span></button>
                <button type="button" className="quick-action" onClick={onGoTwin}><Icon name="twin" size={18} /><span>Open Digital Twin</span></button>
                <button type="button" className="quick-action" onClick={() => { window.location.hash = "FM04"; }}><Icon name="soil" size={18} /><span>Soil Health</span></button>
                <button type="button" className="quick-action" onClick={() => { window.location.hash = "FM14"; }}><Icon name="chart" size={18} /><span>Analytics</span></button>
                <button type="button" className="quick-action" onClick={() => { window.location.hash = "FM15"; }}><Icon name="report" size={18} /><span>Reports</span></button>
              </div>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
