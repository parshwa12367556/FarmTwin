import { useCallback, useEffect, useRef, useState } from "react";
import type { CoordinatePoint, RobotLocation, Selection, TwinLayers, TwinRobot, TwinState } from "../types";
import { computeBounds, statusTone, toMeters, type GeoBounds } from "../utils";

interface Vec3 { x: number; y: number; z: number }
interface Camera { yaw: number; pitch: number; distance: number; target: Vec3 }

interface PolygonPrim {
  kind: "poly";
  pts: Vec3[];
  fill: string;
  stroke?: string;
  strokeWidth?: number;
  alpha?: number;
  pick?: Selection;
}
interface CirclePrim {
  kind: "circle";
  center: Vec3;
  radius: number;
  fill: string;
  stroke?: string;
  pick?: Selection;
}
interface LinePrim {
  kind: "line";
  a: Vec3;
  b: Vec3;
  stroke: string;
  width: number;
  alpha?: number;
}
type Prim = PolygonPrim | CirclePrim | LinePrim;

interface HitTarget {
  depth: number;
  polygon?: Array<[number, number]>;
  circle?: { x: number; y: number; r: number };
  selection: Selection;
}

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

function v(x: number, y: number, z: number): Vec3 { return { x, y, z }; }
function sub(a: Vec3, b: Vec3): Vec3 { return { x: a.x - b.x, y: a.y - b.y, z: a.z - b.z }; }
function cross(a: Vec3, b: Vec3): Vec3 {
  return { x: a.y * b.z - a.z * b.y, y: a.z * b.x - a.x * b.z, z: a.x * b.y - a.y * b.x };
}
function dot(a: Vec3, b: Vec3): number { return a.x * b.x + a.y * b.y + a.z * b.z; }
function norm(a: Vec3): Vec3 {
  const l = Math.hypot(a.x, a.y, a.z) || 1;
  return { x: a.x / l, y: a.y / l, z: a.z / l };
}
function shade(hex: string, factor: number): string {
  const clean = hex.replace("#", "");
  if (clean.length !== 6) return hex;
  const ch = (i: number) => Math.max(0, Math.min(255, Math.round(parseInt(clean.slice(i, i + 2), 16) * factor)));
  return `rgb(${ch(0)},${ch(2)},${ch(4)})`;
}

function toWorld(p: CoordinatePoint, bounds: GeoBounds, y = 0): Vec3 {
  const m = toMeters(p, bounds);
  return { x: m.x, y, z: -m.y };
}

function collectPoints(state: TwinState | null): CoordinatePoint[] {
  if (!state) return [];
  const pts: CoordinatePoint[] = [...state.farm.boundary];
  state.zones.forEach((z) => pts.push(...z.boundary));
  state.sensors.forEach((s) => {
    if (s.position_available && s.latitude !== null && s.longitude !== null)
      pts.push({ latitude: s.latitude, longitude: s.longitude });
  });
  state.robots.forEach((r) => {
    if (r.gps.location_available && r.gps.latitude !== null && r.gps.longitude !== null)
      pts.push({ latitude: r.gps.latitude, longitude: r.gps.longitude });
  });
  return pts;
}

function rotateY(p: Vec3, angle: number): Vec3 {
  const c = Math.cos(angle), s = Math.sin(angle);
  return { x: p.x * c - p.z * s, y: p.y, z: p.x * s + p.z * c };
}

function addBox(
  out: Prim[],
  center: Vec3,
  size: Vec3,
  color: string,
  yaw = 0,
  pick?: Selection,
): void {
  const hx = size.x / 2, hy = size.y / 2, hz = size.z / 2;
  const raw: Vec3[] = [
    v(-hx, -hy, -hz), v(hx, -hy, -hz), v(hx, -hy, hz), v(-hx, -hy, hz),
    v(-hx, hy, -hz), v(hx, hy, -hz), v(hx, hy, hz), v(-hx, hy, hz),
  ];
  const c = raw.map((p) => {
    const r = rotateY(p, yaw);
    return { x: center.x + r.x, y: center.y + r.y, z: center.z + r.z };
  });
  const faces: Array<[number[], Vec3]> = [
    [[0, 3, 2, 1], v(0, -1, 0)],
    [[4, 5, 6, 7], v(0, 1, 0)],
    [[0, 1, 5, 4], v(0, 0, -1)],
    [[1, 2, 6, 5], v(1, 0, 0)],
    [[2, 3, 7, 6], v(0, 0, 1)],
    [[3, 0, 4, 7], v(-1, 0, 0)],
  ];
  const light = norm(v(0.4, 0.85, 0.35));
  for (const [idx, nRaw] of faces) {
    const n = rotateY(nRaw, yaw);
    const pts = idx.map((i) => c[i]);
    out.push({
      kind: "poly", pts,
      fill: shade(color, 0.55 + 0.5 * Math.max(0, dot(n, light))),
      stroke: "rgba(0,0,0,0.35)", strokeWidth: 0.8,
      pick,
    });
  }
}

function addPrism(out: Prim[], center: Vec3, radius: number, height: number, color: string, pick?: Selection): void {
  const sides = 8;
  const light = norm(v(0.4, 0.85, 0.35));
  for (let i = 0; i < sides; i++) {
    const a1 = (i / sides) * Math.PI * 2;
    const a2 = ((i + 1) / sides) * Math.PI * 2;
    const b1 = { x: center.x + Math.cos(a1) * radius, y: center.y, z: center.z + Math.sin(a1) * radius };
    const b2 = { x: center.x + Math.cos(a2) * radius, y: center.y, z: center.z + Math.sin(a2) * radius };
    const t1 = { x: b1.x, y: center.y + height, z: b1.z };
    const t2 = { x: b2.x, y: center.y + height, z: b2.z };
    const n = norm(v(Math.cos((a1 + a2) / 2), 0, Math.sin((a1 + a2) / 2)));
    out.push({
      kind: "poly", pts: [b1, b2, t2, t1],
      fill: shade(color, 0.6 + 0.45 * Math.max(0, dot(n, light))),
      stroke: "rgba(0,0,0,0.3)", strokeWidth: 0.7,
      pick,
    });
  }
  const top: Vec3[] = [];
  for (let i = 0; i < sides; i++) {
    const a = (i / sides) * Math.PI * 2;
    top.push({ x: center.x + Math.cos(a) * radius, y: center.y + height, z: center.z + Math.sin(a) * radius });
  }
  out.push({ kind: "poly", pts: top, fill: shade(color, 1.15), stroke: "rgba(0,0,0,0.3)", pick });
}

function addRobot(out: Prim[], robot: TwinRobot, bounds: GeoBounds, selected: boolean): void {
  if (!robot.gps.location_available || robot.gps.latitude === null || robot.gps.longitude === null) return;
  const p = toWorld({ latitude: robot.gps.latitude, longitude: robot.gps.longitude }, bounds);
  // Heading degrees clockwise from north (-Z). Boxes use local +Z as forward.
  const yaw = -((robot.gps.heading_degrees ?? 0) * Math.PI) / 180;
  const pick: Selection = { kind: "robot", id: robot.robot_uid, data: robot };
  const base = robot.online ? "#B7ECEF" : "#B7C5BC";

  if (selected) {
    out.push({ kind: "circle", center: { x: p.x, y: 0.06, z: p.z }, radius: 2.2, fill: "rgba(183,236,239,0.20)", stroke: "#B7ECEF", pick });
  }
  // Chassis
  addBox(out, { x: p.x, y: 0.45, z: p.z }, { x: 1.25, y: 0.28, z: 1.85 }, base, yaw, pick);
  // Four wheels
  for (const sx of [-0.72, 0.72]) {
    for (const sz of [-0.62, 0.62]) {
      const w = rotateY(v(sx, 0.22, sz), yaw);
      addBox(out, { x: p.x + w.x, y: w.y, z: p.z + w.z }, { x: 0.22, y: 0.44, z: 0.44 }, "#123B2A", yaw, pick);
    }
  }
  // Spray tank (M09)
  addPrism(out, { x: p.x, y: 0.59, z: p.z - 0.28 }, 0.38, 0.72, "#9ED2B1", pick);
  // Solar panel (M10)
  const panel = rotateY(v(0, 0.98, 0.42), yaw);
  addBox(out, { x: p.x + panel.x, y: panel.y, z: p.z + panel.z }, { x: 0.95, y: 0.06, z: 0.65 }, "#176B45", yaw, pick);
  // ESP32 controller (M02)
  const ctrl = rotateY(v(0, 0.74, 0.62), yaw);
  addBox(out, { x: p.x + ctrl.x, y: ctrl.y, z: p.z + ctrl.z }, { x: 0.34, y: 0.18, z: 0.24 }, "#E8BD63", yaw, pick);
  // GPS mast
  const mast = rotateY(v(-0.42, 1.05, -0.55), yaw);
  out.push({
    kind: "line", a: { x: p.x + mast.x, y: 0.55, z: p.z + mast.z },
    b: { x: p.x + mast.x, y: 1.45, z: p.z + mast.z },
    stroke: "#D9EDE5", width: 1.6,
  });
  out.push({
    kind: "circle", center: { x: p.x + mast.x, y: 1.48, z: p.z + mast.z },
    radius: 4.5, fill: robot.gps.freshness === "fresh" ? "#9ED2B1" : "#E8BD63", stroke: "#102D21", pick,
  });
}

function buildPrimitives(
  state: TwinState, history: RobotLocation[], layers: TwinLayers, selection: Selection | null, bounds: GeoBounds,
): Prim[] {
  const out: Prim[] = [];
  const farmPts = state.farm.boundary.length >= 3
    ? state.farm.boundary.map((p) => toWorld(p, bounds, 0))
    : [];

  if (farmPts.length) {
    out.push({
      kind: "poly", pts: farmPts,
      fill: "#1B4A35",
      stroke: selection?.kind === "farm" ? "#B7ECEF" : "#9ED2B1",
      strokeWidth: 2.5,
      pick: { kind: "farm", id: state.farm.farm_id, data: state.farm },
    });
    // Boundary perimeter stakes
    farmPts.forEach((p, i) => {
      out.push({
        kind: "line", a: { x: p.x, y: 0, z: p.z }, b: { x: p.x, y: 0.55, z: p.z },
        stroke: "#9ED2B1", width: 1.5,
      });
      out.push({
        kind: "circle", center: { x: p.x, y: 0.58, z: p.z }, radius: 3, fill: "#BAEFCC",
        pick: { kind: "farm", id: state.farm.farm_id, data: state.farm },
      });
      const next = farmPts[(i + 1) % farmPts.length];
      out.push({
        kind: "line", a: { x: p.x, y: 0.55, z: p.z }, b: { x: next.x, y: 0.55, z: next.z },
        stroke: "rgba(186,239,204,0.65)", width: 1.2,
      });
    });
  }

  if (layers.zones) {
    state.zones.forEach((z, i) => {
      const active = selection?.kind === "zone" && selection.id === z.zone_id;
      const color = ZONE_COLORS[i % ZONE_COLORS.length];
      out.push({
        kind: "poly",
        pts: z.boundary.map((p) => toWorld(p, bounds, 0.03)),
        fill: color,
        alpha: active ? 0.36 : 0.18,
        stroke: color,
        strokeWidth: active ? 2.5 : 1.2,
        pick: { kind: "zone", id: z.zone_id, data: z },
      });
    });
  }

  if (layers.history && history.length > 1) {
    const pts = history
      .filter((h) => h.latitude !== null && h.longitude !== null)
      .map((h) => toWorld({ latitude: h.latitude, longitude: h.longitude }, bounds, 0.09));
    for (let i = 1; i < pts.length; i++) {
      out.push({ kind: "line", a: pts[i - 1], b: pts[i], stroke: "#B7ECEF", width: 2, alpha: 0.8 });
    }
  }

  if (layers.sensors) {
    state.sensors.forEach((s) => {
      if (!s.position_available || s.latitude === null || s.longitude === null) return;
      const p = toWorld({ latitude: s.latitude, longitude: s.longitude }, bounds);
      const active = selection?.kind === "sensor" && selection.id === s.device_id;
      const tone = statusTone(s.freshness || (s.online ? "online" : "unknown"));
      const color = TONE_COLORS[tone];
      const pick: Selection = { kind: "sensor", id: s.device_id, data: s };
      addBox(out, { x: p.x, y: 0.38, z: p.z }, { x: 0.12, y: 0.76, z: 0.12 }, "#B7C5BC", 0, pick);
      out.push({
        kind: "circle", center: { x: p.x, y: 0.9, z: p.z }, radius: active ? 9 : 6,
        fill: color, stroke: active ? "#B7ECEF" : "#102D21", pick,
      });
    });
  }

  if (layers.robots) {
    state.robots.forEach((r) => {
      addRobot(out, r, bounds, selection?.kind === "robot" && selection.id === r.robot_uid);
    });
  }
  return out;
}

function pointInPolygon(pt: [number, number], poly: Array<[number, number]>): boolean {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const xi = poly[i][0], yi = poly[i][1], xj = poly[j][0], yj = poly[j][1];
    if ((yi > pt[1]) !== (yj > pt[1]) && pt[0] < ((xj - xi) * (pt[1] - yi)) / (yj - yi) + xi) {
      inside = !inside;
    }
  }
  return inside;
}

export function TwinScene3D({ state, history, layers, selection, onSelect }: Props) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const hitsRef = useRef<HitTarget[]>([]);
  const camRef = useRef<Camera>({ yaw: 0.65, pitch: 0.58, distance: 120, target: v(0, 0, 0) });
  const dragRef = useRef<{ mode: "rotate" | "pan"; x: number; y: number } | null>(null);
  const [cameraLabel, setCameraLabel] = useState("");
  const [tick, setTick] = useState(0);

  const bounds = state ? computeBounds(collectPoints(state)) : null;
  const span = bounds ? Math.max(bounds.widthM, bounds.heightM, 20) : 120;
  const defaultDistance = Math.max(30, span * 1.5);

  const resetCamera = useCallback(() => {
    camRef.current = { yaw: 0.65, pitch: 0.58, distance: defaultDistance, target: v(0, 0, 0) };
    setCameraLabel(`Zoom ${Math.round(defaultDistance)} m`);
    setTick((t) => t + 1);
  }, [defaultDistance]);

  useEffect(() => { resetCamera(); }, [resetCamera]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const draw = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const rect = canvas.getBoundingClientRect();
      const width = Math.max(1, Math.floor(rect.width));
      const height = Math.max(1, Math.floor(rect.height));
      if (canvas.width !== Math.floor(width * dpr) || canvas.height !== Math.floor(height * dpr)) {
        canvas.width = Math.floor(width * dpr);
        canvas.height = Math.floor(height * dpr);
      }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, width, height);
      const grad = ctx.createLinearGradient(0, 0, 0, height);
      grad.addColorStop(0, "#123B2A");
      grad.addColorStop(1, "#0C241A");
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, width, height);

      if (!state || !bounds) return;
      const cam = camRef.current;
      const camPos: Vec3 = {
        x: cam.target.x + cam.distance * Math.cos(cam.pitch) * Math.sin(cam.yaw),
        y: cam.target.y + cam.distance * Math.sin(cam.pitch),
        z: cam.target.z + cam.distance * Math.cos(cam.pitch) * Math.cos(cam.yaw),
      };
      const forward = norm(sub(cam.target, camPos));
      const right = norm(cross(forward, v(0, 1, 0)));
      const up = cross(right, forward);
      const f = height / (2 * Math.tan((50 * Math.PI) / 360));

      const project = (p: Vec3): [number, number, number] => {
        const rel = sub(p, camPos);
        const depth = dot(rel, forward);
        return [width / 2 + (dot(rel, right) * f) / Math.max(0.1, depth),
          height / 2 - (dot(rel, up) * f) / Math.max(0.1, depth), depth];
      };

      const prims = buildPrimitives(state, history, layers, selection, bounds);
      const sorted = prims
        .map((prim) => {
          const pts = prim.kind === "poly" ? prim.pts : prim.kind === "circle" ? [prim.center] : [prim.a, prim.b];
          const depth = pts.reduce((s, p) => s + project(p)[2], 0) / pts.length;
          return { prim, depth };
        })
        .sort((a, b) => b.depth - a.depth);

      const hits: HitTarget[] = [];
      for (const { prim, depth } of sorted) {
        const alpha = prim.kind === "poly" ? prim.alpha : prim.kind === "line" ? prim.alpha : undefined;
        ctx.globalAlpha = alpha ?? 1;
        if (prim.kind === "poly") {
          const sp = prim.pts.map(project);
          ctx.beginPath();
          ctx.moveTo(sp[0][0], sp[0][1]);
          for (let i = 1; i < sp.length; i++) ctx.lineTo(sp[i][0], sp[i][1]);
          ctx.closePath();
          ctx.fillStyle = prim.fill;
          ctx.fill();
          if (prim.stroke) {
            ctx.strokeStyle = prim.stroke;
            ctx.lineWidth = prim.strokeWidth ?? 1;
            ctx.stroke();
          }
          if (prim.pick) {
            hits.push({ depth, polygon: sp.map((p) => [p[0], p[1]]), selection: prim.pick });
          }
        } else if (prim.kind === "line") {
          const a = project(prim.a), b = project(prim.b);
          ctx.beginPath();
          ctx.moveTo(a[0], a[1]);
          ctx.lineTo(b[0], b[1]);
          ctx.strokeStyle = prim.stroke;
          ctx.lineWidth = prim.width;
          ctx.stroke();
        } else {
          const [sx, sy] = project(prim.center);
          const scale = f / Math.max(0.5, depth);
          const r = Math.max(2, Math.min(24, prim.radius * scale * 0.35));
          ctx.beginPath();
          ctx.arc(sx, sy, r, 0, Math.PI * 2);
          ctx.fillStyle = prim.fill;
          ctx.fill();
          if (prim.stroke) {
            ctx.strokeStyle = prim.stroke;
            ctx.lineWidth = 1.2;
            ctx.stroke();
          }
          if (prim.pick) hits.push({ depth, circle: { x: sx, y: sy, r: r + 4 }, selection: prim.pick });
        }
      }
      ctx.globalAlpha = 1;
      hitsRef.current = hits;
    };

    draw();
    const ro = new ResizeObserver(draw);
    ro.observe(canvas);
    return () => ro.disconnect();
  }, [state, history, layers, selection, bounds, tick]);

  function onPointerDown(e: React.PointerEvent<HTMLCanvasElement>) {
    const mode = e.button === 2 || e.shiftKey ? "pan" : "rotate";
    dragRef.current = { mode, x: e.clientX, y: e.clientY };
    e.currentTarget.setPointerCapture(e.pointerId);
  }

  function onPointerMove(e: React.PointerEvent<HTMLCanvasElement>) {
    const drag = dragRef.current;
    if (!drag) return;
    const dx = e.clientX - drag.x;
    const dy = e.clientY - drag.y;
    drag.x = e.clientX;
    drag.y = e.clientY;
    const cam = camRef.current;
    if (drag.mode === "rotate") {
      cam.yaw -= dx * 0.008;
      cam.pitch = Math.max(0.12, Math.min(1.38, cam.pitch + dy * 0.006));
    } else {
      const scale = cam.distance * 0.0025;
      cam.target.x -= (dx * Math.cos(cam.yaw) + dy * Math.sin(cam.yaw) * Math.sin(cam.pitch)) * scale;
      cam.target.z += (dy * Math.cos(cam.yaw) * Math.cos(cam.pitch) - dx * Math.sin(cam.yaw)) * scale;
    }
    setCameraLabel(`Zoom ${Math.round(cam.distance)} m`);
    setTick((t) => t + 1);
  }

  function onWheel(e: React.WheelEvent<HTMLCanvasElement>) {
    const cam = camRef.current;
    cam.distance = Math.max(5, Math.min(3000, cam.distance * (e.deltaY > 0 ? 1.12 : 0.89)));
    setCameraLabel(`Zoom ${Math.round(cam.distance)} m`);
    setTick((t) => t + 1);
  }

  function onClick(e: React.MouseEvent<HTMLCanvasElement>) {
    const rect = e.currentTarget.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    for (const hit of [...hitsRef.current].sort((a, b) => a.depth - b.depth)) {
      if (hit.circle && Math.hypot(x - hit.circle.x, y - hit.circle.y) <= hit.circle.r) {
        onSelect(hit.selection);
        return;
      }
      if (hit.polygon && pointInPolygon([x, y], hit.polygon)) {
        onSelect(hit.selection);
        return;
      }
    }
    onSelect(null);
  }

  const locatedRobots = state?.robots.filter((r) => r.gps.location_available).length ?? 0;

  return (
    <div className="scene3d-wrap">
      <canvas
        ref={canvasRef}
        className="scene3d-canvas"
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={() => { dragRef.current = null; }}
        onPointerCancel={() => { dragRef.current = null; }}
        onWheel={onWheel}
        onClick={onClick}
        onContextMenu={(e) => e.preventDefault()}
      />
      {(!state || !bounds) && (
        <div className="viewport-empty overlay-empty">
          <div className="empty-icon" aria-hidden="true">🧊</div>
          <h4>No 3D geometry available</h4>
          <p className="muted">Register a real farm boundary and device coordinates in Setup first.</p>
        </div>
      )}
      <div className="scene3d-hud">
        <span>Drag: rotate · Shift/Right-drag: pan · Scroll: zoom</span>
        <span>{cameraLabel}</span>
        {state && locatedRobots === 0 && <span className="muted">No robot GPS fix yet</span>}
        <button type="button" className="btn ghost small" onClick={resetCamera}>Reset view</button>
      </div>
    </div>
  );
}
