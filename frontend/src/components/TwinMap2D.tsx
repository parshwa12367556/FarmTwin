import { useMemo } from "react";
import type { CoordinatePoint, RobotLocation, Selection, TwinLayers, TwinState } from "../types";
import { computeBounds, fmtVal, statusTone, toMeters, type GeoBounds } from "../utils";

const W = 1000;
const H = 660;
const PAD = 72;

interface Props {
  state: TwinState | null;
  history: RobotLocation[];
  layers: TwinLayers;
  selection: Selection | null;
  onSelect: (s: Selection | null) => void;
}

const ZONE_COLORS = ["#9ED2B1", "#B7ECEF", "#E9D38C", "#C9BCE6", "#8CD3CD", "#E8B3C7"];
const TONE_COLORS = {
  ok: "#9ED2B1",
  warn: "#E8BD63",
  bad: "#F19A92",
  neutral: "#B7C5BC",
};

function pointToSvg(p: CoordinatePoint, bounds: GeoBounds, scale: number): [number, number] {
  const m = toMeters(p, bounds);
  return [W / 2 + m.x * scale, H / 2 - m.y * scale];
}

function polygon(points: CoordinatePoint[], bounds: GeoBounds, scale: number): string {
  return points.map((p) => pointToSvg(p, bounds, scale).join(",")).join(" ");
}

function collectPoints(state: TwinState | null): CoordinatePoint[] {
  if (!state) return [];
  const all: CoordinatePoint[] = [...state.farm.boundary];
  state.zones.forEach((z) => all.push(...z.boundary));
  state.sensors.forEach((s) => {
    if (s.position_available && s.latitude !== null && s.longitude !== null) {
      all.push({ latitude: s.latitude, longitude: s.longitude });
    }
  });
  state.robots.forEach((r) => {
    if (r.gps.location_available && r.gps.latitude !== null && r.gps.longitude !== null) {
      all.push({ latitude: r.gps.latitude, longitude: r.gps.longitude });
    }
  });
  return all;
}

export function TwinMap2D({ state, history, layers, selection, onSelect }: Props) {
  const geom = useMemo(() => {
    const pts = collectPoints(state);
    if (!pts.length) return null;
    const bounds = computeBounds(pts);
    const spanX = Math.max(bounds.widthM, 20);
    const spanY = Math.max(bounds.heightM, 20);
    const scale = Math.min((W - PAD * 2) / spanX, (H - PAD * 2) / spanY);
    return { bounds, scale };
  }, [state]);

  if (!state || !geom) {
    return (
      <div className="viewport-empty">
        <div className="empty-icon" aria-hidden="true">🗺️</div>
        <h4>No georeferenced farm yet</h4>
        <p className="muted">Register a farm boundary and real device positions in Setup to render the 2D twin.</p>
      </div>
    );
  }

  const { bounds, scale } = geom;
  const farmPoints = state.farm.boundary.length >= 3 ? polygon(state.farm.boundary, bounds, scale) : "";
  const historyPts = layers.history
    ? history
        .filter((h) => h.latitude !== null && h.longitude !== null)
        .map((h) => pointToSvg({ latitude: h.latitude, longitude: h.longitude }, bounds, scale))
    : [];
  const scaleMeters = 100 / scale;

  return (
    <div className="map-canvas-wrap">
      <svg className="twin-svg" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="2D geographical farm twin">
        <defs>
          <pattern id="grid" width="50" height="50" patternUnits="userSpaceOnUse">
            <path d="M 50 0 L 0 0 0 50" fill="none" stroke="rgba(183,236,239,0.09)" strokeWidth="1" />
          </pattern>
        </defs>
        <rect x="0" y="0" width={W} height={H} fill="#102D21" />
        <rect x="0" y="0" width={W} height={H} fill="url(#grid)" />

        {/* Farm boundary */}
        {farmPoints && (
          <polygon
            points={farmPoints}
            fill="rgba(186,239,204,0.11)"
            stroke={selection?.kind === "farm" ? "#B7ECEF" : "#9ED2B1"}
            strokeWidth={selection?.kind === "farm" ? 3 : 2}
            strokeDasharray={state.farm.status === "draft" ? "8 5" : undefined}
            className="clickable-shape"
            onClick={() => onSelect({ kind: "farm", id: state.farm.farm_id, data: state.farm })}
          >
            <title>{`${state.farm.farm_name} · ${fmtVal(state.farm.area_acres, "acres")} · ${state.farm.status}`}</title>
          </polygon>
        )}

        {/* Zones */}
        {layers.zones && state.zones.map((z, i) => {
          const active = selection?.kind === "zone" && selection.id === z.zone_id;
          const color = ZONE_COLORS[i % ZONE_COLORS.length];
          return (
            <polygon
              key={z.zone_id}
              points={polygon(z.boundary, bounds, scale)}
              fill={color}
              fillOpacity={active ? 0.28 : 0.13}
              stroke={color}
              strokeWidth={active ? 3 : 1.5}
              className="clickable-shape"
              onClick={(e) => {
                e.stopPropagation();
                onSelect({ kind: "zone", id: z.zone_id, data: z });
              }}
            >
              <title>{`${z.name}${z.crop ? ` · ${z.crop}` : ""} · ${fmtVal(z.area_acres, "acres")}`}</title>
            </polygon>
          );
        })}

        {/* Zone labels */}
        {layers.zones && state.zones.map((z, i) => {
          const cx = z.boundary.reduce((s, p) => s + p.latitude, 0) / Math.max(1, z.boundary.length);
          const cy = z.boundary.reduce((s, p) => s + p.longitude, 0) / Math.max(1, z.boundary.length);
          const [x, y] = pointToSvg({ latitude: cx, longitude: cy }, bounds, scale);
          return (
            <text key={`label-${z.zone_id}`} x={x} y={y} textAnchor="middle" className="svg-label"
              fill={ZONE_COLORS[i % ZONE_COLORS.length]}>
              {z.name}
            </text>
          );
        })}

        {/* History trail */}
        {historyPts.length > 1 && (
          <>
            <polyline points={historyPts.map((p) => p.join(",")).join(" ")}
              fill="none" stroke="#B7ECEF" strokeWidth="2" strokeOpacity="0.75" strokeDasharray="5 4" />
            {historyPts.map((p, i) => (
              <circle key={`h-${i}`} cx={p[0]} cy={p[1]} r="2.5" fill="#B7ECEF" fillOpacity="0.7" />
            ))}
          </>
        )}

        {/* Sensors with registered positions */}
        {layers.sensors && state.sensors.filter((s) => s.position_available && s.latitude !== null && s.longitude !== null).map((s) => {
          const [x, y] = pointToSvg({ latitude: s.latitude!, longitude: s.longitude! }, bounds, scale);
          const active = selection?.kind === "sensor" && selection.id === s.device_id;
          const tone = statusTone(s.freshness || (s.online ? "online" : "unknown"));
          const color = TONE_COLORS[tone];
          return (
            <g key={s.device_id} className="clickable-shape"
              onClick={(e) => { e.stopPropagation(); onSelect({ kind: "sensor", id: s.device_id, data: s }); }}>
              {active && <circle cx={x} cy={y} r="15" fill="none" stroke="#B7ECEF" strokeOpacity="0.85" strokeWidth="1.5" />}
              <circle cx={x} cy={y} r="8" fill={color} stroke="#102D21" strokeWidth="2" />
              <text x={x + 12} y={y + 4} className="svg-small-label">{s.device_name || s.device_id}</text>
              <title>{`${s.device_name || s.device_id} · ${s.freshness} · ${s.readings.length} readings`}</title>
            </g>
          );
        })}

        {/* Robots with real GPS fixes */}
        {layers.robots && state.robots.filter((r) => r.gps.location_available && r.gps.latitude !== null && r.gps.longitude !== null).map((r) => {
          const [x, y] = pointToSvg({ latitude: r.gps.latitude!, longitude: r.gps.longitude! }, bounds, scale);
          const heading = r.gps.heading_degrees ?? 0;
          const active = selection?.kind === "robot" && selection.id === r.robot_uid;
          const color = r.online ? "#B7ECEF" : "#B7C5BC";
          return (
            <g key={r.robot_uid} transform={`translate(${x} ${y})`} className="clickable-shape"
              onClick={(e) => { e.stopPropagation(); onSelect({ kind: "robot", id: r.robot_uid, data: r }); }}>
              {active && <circle r="20" fill="none" stroke="#B7ECEF" strokeOpacity="0.85" strokeWidth="1.5" />}
              <g transform={`rotate(${heading})`}>
                <polygon points="0,-13 9,10 0,5 -9,10" fill={color} stroke="#102D21" strokeWidth="2" />
              </g>
              <text x="14" y="4" className="svg-small-label">{r.name}</text>
              <title>{`${r.name} · ${r.movement_state} · GPS ${r.gps.freshness}`}</title>
            </g>
          );
        })}

        {/* North arrow */}
        <g transform={`translate(${W - 52}, 48)`}>
          <circle r="22" fill="rgba(18,59,42,0.85)" stroke="rgba(183,236,239,0.3)" />
          <polygon points="0,-15 6,8 0,3 -6,8" fill="#B7ECEF" />
          <text x="0" y="20" textAnchor="middle" className="svg-small-label">N</text>
        </g>

        {/* Scale bar */}
        <g transform={`translate(${PAD}, ${H - 38})`}>
          <line x1="0" y1="0" x2="100" y2="0" stroke="#D9EDE5" strokeWidth="2" />
          <line x1="0" y1="-5" x2="0" y2="5" stroke="#D9EDE5" strokeWidth="2" />
          <line x1="100" y1="-5" x2="100" y2="5" stroke="#D9EDE5" strokeWidth="2" />
          <text x="50" y="-9" textAnchor="middle" className="svg-small-label">
            {scaleMeters >= 1000 ? `${(scaleMeters / 1000).toFixed(1)} km` : `${scaleMeters.toFixed(0)} m`}
          </text>
        </g>
      </svg>
      <div className="viewport-legend">
        <span><i className="dot dot-ok" /> Fresh</span>
        <span><i className="dot dot-warn" /> Stale / draft</span>
        <span><i className="dot dot-bad" /> Fault</span>
        <span><i className="dot dot-neutral" /> No data</span>
        <span className="muted">{fmtVal(state.farm.area_acres, "acres")} · rev {state.farm.revision}</span>
      </div>
    </div>
  );
}
