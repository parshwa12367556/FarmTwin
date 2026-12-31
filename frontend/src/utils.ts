import type { CoordinatePoint } from "./types";

export const METERS_PER_DEG_LAT = 111_320;

export interface Point2D {
  x: number;
  y: number;
}

export interface GeoBounds {
  minLat: number;
  maxLat: number;
  minLon: number;
  maxLon: number;
  meanLat: number;
  centerLat: number;
  centerLon: number;
  widthM: number;
  heightM: number;
}

/** Local ENU approximation in meters, centered on the farm boundary centroid. */
export function computeBounds(points: CoordinatePoint[]): GeoBounds {
  if (!points.length) {
    return {
      minLat: 0, maxLat: 0, minLon: 0, maxLon: 0,
      meanLat: 0, centerLat: 0, centerLon: 0, widthM: 0, heightM: 0,
    };
  }
  let minLat = Infinity, maxLat = -Infinity, minLon = Infinity, maxLon = -Infinity;
  let sumLat = 0;
  for (const p of points) {
    minLat = Math.min(minLat, p.latitude);
    maxLat = Math.max(maxLat, p.latitude);
    minLon = Math.min(minLon, p.longitude);
    maxLon = Math.max(maxLon, p.longitude);
    sumLat += p.latitude;
  }
  const meanLat = sumLat / points.length;
  const lonScale = METERS_PER_DEG_LAT * Math.cos((meanLat * Math.PI) / 180);
  return {
    minLat, maxLat, minLon, maxLon, meanLat,
    centerLat: (minLat + maxLat) / 2,
    centerLon: (minLon + maxLon) / 2,
    widthM: (maxLon - minLon) * lonScale,
    heightM: (maxLat - minLat) * METERS_PER_DEG_LAT,
  };
}

export function toMeters(p: CoordinatePoint, bounds: GeoBounds): Point2D {
  const lonScale = METERS_PER_DEG_LAT * Math.cos((bounds.meanLat * Math.PI) / 180);
  return {
    x: (p.longitude - bounds.centerLon) * lonScale,
    y: (p.latitude - bounds.centerLat) * METERS_PER_DEG_LAT,
  };
}

export function polygonAreaSqm(points: CoordinatePoint[], bounds: GeoBounds): number {
  const pts = points.map((p) => toMeters(p, bounds));
  let sum = 0;
  for (let i = 0; i < pts.length; i++) {
    const a = pts[i];
    const b = pts[(i + 1) % pts.length];
    sum += a.x * b.y - b.x * a.y;
  }
  return Math.abs(sum) / 2;
}

export function centroidOf(points: CoordinatePoint[]): CoordinatePoint | null {
  if (!points.length) return null;
  const sum = points.reduce(
    (acc, p) => ({ latitude: acc.latitude + p.latitude, longitude: acc.longitude + p.longitude }),
    { latitude: 0, longitude: 0 },
  );
  return { latitude: sum.latitude / points.length, longitude: sum.longitude / points.length };
}

export function fmtVal(val: unknown, unit?: string | null): string {
  if (val === null || val === undefined || val === "") return "—";
  if (typeof val === "number") {
    const formatted = Number.isInteger(val) ? String(val) : val.toFixed(2).replace(/\.?0+$/, "");
    return unit ? `${formatted} ${unit}` : formatted;
  }
  if (typeof val === "boolean") return val ? "Yes" : "No";
  return unit ? `${String(val)} ${unit}` : String(val);
}

export function fmtTime(iso?: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  return d.toLocaleString(undefined, {
    year: "numeric", month: "short", day: "2-digit",
    hour: "2-digit", minute: "2-digit", second: "2-digit",
  });
}

export function fmtAgo(iso?: string | null): string {
  if (!iso) return "never";
  const t = new Date(iso).getTime();
  if (Number.isNaN(t)) return "unknown";
  const s = Math.max(0, Math.round((Date.now() - t) / 1000));
  if (s < 60) return `${s}s ago`;
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`;
  return `${Math.floor(s / 86400)}d ago`;
}

export function statusTone(status?: string | null): "ok" | "warn" | "bad" | "neutral" {
  const s = String(status ?? "").toLowerCase();
  if (["online", "fresh", "available", "active", "verified", "connected", "healthy", "success", "resolved", "idle"].includes(s)) return "ok";
  if (["stale", "draft", "maintenance", "degraded", "pending", "unknown", "no_data"].includes(s)) return "warn";
  if (["fault", "critical", "error", "offline", "emergency", "disabled", "inactive", "revoked", "high"].includes(s)) return "bad";
  return "neutral";
}

export function pretty(label?: string | null): string {
  if (!label) return "—";
  return String(label)
    .replace(/[_-]+/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

export function deepValue(obj: unknown, path: string): unknown {
  return path.split(".").reduce<unknown>((acc, key) => {
    if (acc && typeof acc === "object" && key in (acc as Record<string, unknown>)) {
      return (acc as Record<string, unknown>)[key];
    }
    return undefined;
  }, obj);
}

export function asArray<T>(value: T[] | { items?: T[] } | null | undefined): T[] {
  if (Array.isArray(value)) return value;
  if (value && typeof value === "object" && Array.isArray(value.items)) return value.items;
  return [];
}

export function downloadBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename || "report";
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 2000);
}

export function newMessageId(prefix = "ft"): string {
  const rand = Math.random().toString(36).slice(2, 10);
  return `${prefix}_${Date.now().toString(36)}_${rand}`;
}

export function nowIso(): string {
  return new Date().toISOString();
}

export const SQM_PER_ACRE = 4046.8564224;
export const SQM_PER_HECTARE = 10_000;

type Pt = [number, number]; // [latitude, longitude]

const POLY_EPS = 1e-12;

function polyCross(o: Pt, p: Pt, q: Pt): number {
  return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0]);
}

function polyOnSegment(a: Pt, b: Pt, p: Pt): boolean {
  return (
    Math.min(a[0], b[0]) - POLY_EPS <= p[0] && p[0] <= Math.max(a[0], b[0]) + POLY_EPS
    && Math.min(a[1], b[1]) - POLY_EPS <= p[1] && p[1] <= Math.max(a[1], b[1]) + POLY_EPS
  );
}

function polySegmentsIntersect(a: Pt, b: Pt, c: Pt, d: Pt): boolean {
  const d1 = polyCross(c, d, a);
  const d2 = polyCross(c, d, b);
  const d3 = polyCross(a, b, c);
  const d4 = polyCross(a, b, d);
  if (((d1 > POLY_EPS && d2 < -POLY_EPS) || (d1 < -POLY_EPS && d2 > POLY_EPS))
    && ((d3 > POLY_EPS && d4 < -POLY_EPS) || (d3 < -POLY_EPS && d4 > POLY_EPS))) return true;
  return (Math.abs(d1) <= POLY_EPS && polyOnSegment(c, d, a))
    || (Math.abs(d2) <= POLY_EPS && polyOnSegment(c, d, b))
    || (Math.abs(d3) <= POLY_EPS && polyOnSegment(a, b, c))
    || (Math.abs(d4) <= POLY_EPS && polyOnSegment(a, b, d));
}

/**
 * Client-side pre-check mirroring backend location_service.validate_polygon.
 * The backend remains authoritative for validation, area and persistence.
 */
export function polygonIssues(points: CoordinatePoint[]): string[] {
  const issues: string[] = [];
  if (points.length < 4) {
    issues.push("Draw at least 4 boundary corners to close the polygon.");
    return issues;
  }
  if (points.length > 2000) issues.push("Polygon exceeds the maximum of 2000 vertices.");
  if (points.some((p) => !Number.isFinite(p.latitude) || !Number.isFinite(p.longitude)
    || p.latitude < -90 || p.latitude > 90 || p.longitude < -180 || p.longitude > 180)) {
    issues.push("Every corner must have a valid WGS84 latitude (-90…90) and longitude (-180…180).");
    return issues;
  }
  const pts: Pt[] = points.map((p) => [p.latitude, p.longitude]);
  for (let i = 0; i < pts.length - 1; i++) {
    if (pts[i][0] === pts[i + 1][0] && pts[i][1] === pts[i + 1][1]) {
      issues.push("Consecutive duplicate corners are not allowed.");
      break;
    }
  }
  const ring = pts.length >= 2 && pts[0][0] === pts[pts.length - 1][0] && pts[0][1] === pts[pts.length - 1][1]
    ? pts.slice(0, -1) : pts;
  if (ring.length < 3) {
    issues.push("Draw at least 4 distinct boundary corners to close the polygon.");
    return issues;
  }
  if (new Set(ring.map((p) => p.join(","))).size !== ring.length) {
    issues.push("Repeated corners create a pinched polygon; remove duplicate vertices.");
  }
  const n = ring.length;
  const segs: Array<[Pt, Pt]> = Array.from({ length: n }, (_, i) => [ring[i], ring[(i + 1) % n]]);
  for (let i = 0; i < n; i++) {
    for (let j = i + 2; j < n; j++) {
      if (i === 0 && j === n - 1) continue;
      if (polySegmentsIntersect(segs[i][0], segs[i][1], segs[j][0], segs[j][1])) {
        issues.push("Boundary edges cross or overlap; fix the self-intersecting polygon before review.");
        return issues;
      }
    }
  }
  if (polygonAreaSqm(points, computeBounds(points)) <= 0) {
    issues.push("Boundary has zero area; add corners that enclose a real field.");
  }
  return issues;
}

export function formatAreaParts(areaSqm: number | null): { hectares: string; acres: string; sqm: string } {
  if (areaSqm === null || !Number.isFinite(areaSqm)) {
    return { hectares: "—", acres: "—", sqm: "—" };
  }
  return {
    hectares: fmtVal(areaSqm / SQM_PER_HECTARE, "ha"),
    acres: fmtVal(areaSqm / SQM_PER_ACRE, "acres"),
    sqm: fmtVal(areaSqm, "m²"),
  };
}
