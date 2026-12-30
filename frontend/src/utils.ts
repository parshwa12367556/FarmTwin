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
