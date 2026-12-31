import type { CoordinatePoint } from "../types";

/** Geoapify browser key (public by design; restrict by HTTP referrer / origin in Geoapify MyProjects). */
export const GEOAPIFY_API_KEY = (process.env.NEXT_PUBLIC_GEOAPIFY_API_KEY || "").trim();

export type MapStyleId = "osm-bright" | "klokantech-basic" | "osm-bright-grey" | "osm-carto";

export interface MapStyle {
  id: MapStyleId;
  label: string;
  attribution: string;
  requiresOpenMapTiles: boolean;
}

const OSM_CREDIT = '<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">© OpenStreetMap</a> contributors';
const GEAPIFY_CREDIT = 'Powered by <a href="https://www.geoapify.com/" target="_blank" rel="noopener noreferrer">Geoapify</a>';
const OMT_CREDIT = '<a href="https://openmaptiles.org/" target="_blank" rel="noopener noreferrer">© OpenMapTiles</a>';

export const MAP_STYLES: MapStyle[] = [
  {
    id: "osm-bright",
    label: "Standard (labeled)",
    attribution: `${GEAPIFY_CREDIT} | ${OMT_CREDIT} ${OSM_CREDIT}`,
    requiresOpenMapTiles: true,
  },
  {
    id: "klokantech-basic",
    label: "Basic (labeled)",
    attribution: `${GEAPIFY_CREDIT} | ${OMT_CREDIT} ${OSM_CREDIT}`,
    requiresOpenMapTiles: true,
  },
  {
    id: "osm-carto",
    label: "OSM Carto",
    attribution: `${GEAPIFY_CREDIT} | ${OSM_CREDIT}`,
    requiresOpenMapTiles: false,
  },
];

export function getMapStyle(id: MapStyleId): MapStyle {
  return MAP_STYLES.find((s) => s.id === id) ?? MAP_STYLES[0];
}

export function tileUrl(
  style: MapStyleId,
  z: number | string,
  x: number | string,
  y: number | string,
  retina: boolean,
): string {
  const suffix = retina ? `@2x.png` : `.png`;
  return `https://maps.geoapify.com/v1/tile/${style}/${z}/${x}/${y}${suffix}?apiKey=${encodeURIComponent(GEOAPIFY_API_KEY)}`;
}

export interface PlaceSuggestion {
  id: string;
  label: string;
  detail: string;
  resultType: string;
  latitude: number;
  longitude: number;
  category?: string | null;
}

export class GeoapifyError extends Error {
  status: number;
  constructor(message: string, status = 0) {
    super(message);
    this.name = "GeoapifyError";
    this.status = status;
  }
}

interface AutocompleteResult {
  formatted?: string;
  name?: string;
  address_line1?: string;
  address_line2?: string;
  result_type?: string;
  category?: string;
  lat?: number;
  lon?: number;
  place_id?: string;
}

interface PlacesFeature {
  properties?: {
    place_id?: string;
    name?: string;
    formatted?: string;
    categories?: string[];
    lat?: number;
    lon?: number;
  };
  geometry?: { coordinates?: [number, number] };
}

const CACHE_TTL_MS = 10 * 60 * 1000;
const CACHE_MAX = 80;
const MIN_REQUEST_GAP_MS = 400;
const cache = new Map<string, { at: number; items: PlaceSuggestion[] }>();
let lastRequestAt = 0;

function cacheGet(key: string): PlaceSuggestion[] | null {
  const hit = cache.get(key);
  if (!hit) return null;
  if (Date.now() - hit.at > CACHE_TTL_MS) {
    cache.delete(key);
    return null;
  }
  return hit.items;
}

function cacheSet(key: string, items: PlaceSuggestion[]): void {
  if (cache.size >= CACHE_MAX) {
    const oldest = cache.keys().next().value;
    if (oldest !== undefined) cache.delete(oldest);
  }
  cache.set(key, { at: Date.now(), items });
}

async function waitForRateLimit(signal?: AbortSignal): Promise<void> {
  if (signal?.aborted) throw new DOMException("Aborted", "AbortError");
  const wait = MIN_REQUEST_GAP_MS - (Date.now() - lastRequestAt);
  if (wait <= 0) return;
  await new Promise<void>((resolve, reject) => {
    const timer = window.setTimeout(() => {
      signal?.removeEventListener("abort", onAbort);
      resolve();
    }, wait);
    const onAbort = () => {
      window.clearTimeout(timer);
      reject(new DOMException("Aborted", "AbortError"));
    };
    signal?.addEventListener("abort", onAbort, { once: true });
  });
}

function assertKey(): void {
  if (!GEOAPIFY_API_KEY) {
    throw new GeoapifyError(
      "Geoapify API key is not configured. Set NEXT_PUBLIC_GEOAPIFY_API_KEY in frontend/.env.local.",
      401,
    );
  }
}

async function fetchJson<T>(url: string, signal?: AbortSignal): Promise<T> {
  assertKey();
  await waitForRateLimit(signal);
  lastRequestAt = Date.now();
  let res: Response;
  try {
    res = await fetch(url, { signal, headers: { Accept: "application/json" } });
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") throw err;
    throw new GeoapifyError("Geoapify is unreachable. Check network connectivity.", 0);
  }
  if (!res.ok) {
    if (res.status === 429 || res.status === 403) {
      throw new GeoapifyError(
        "Geoapify daily quota or key restriction limit reached. Check your Geoapify project and try again later.",
        res.status,
      );
    }
    throw new GeoapifyError(`Geoapify request failed (HTTP ${res.status}).`, res.status);
  }
  try {
    return (await res.json()) as T;
  } catch {
    throw new GeoapifyError("Geoapify returned an invalid response.", 502);
  }
}

/** Parse explicit decimal-degree coordinate queries such as "4.1235, 101.1234". */
export function parseCoordinateQuery(text: string): CoordinatePoint | null {
  const cleaned = text.trim().replace(/[()]/g, "");
  const match = cleaned.match(/^\s*(-?\d{1,2}(?:\.\d+)?)\s*[,;\s]\s*(-?\d{1,3}(?:\.\d+)?)\s*$/);
  if (!match) return null;
  const latitude = Number(match[1]);
  const longitude = Number(match[2]);
  if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) return null;
  if (latitude < -90 || latitude > 90 || longitude < -180 || longitude > 180) return null;
  return { latitude, longitude };
}

function toSuggestion(r: AutocompleteResult, index: number): PlaceSuggestion | null {
  if (typeof r.lat !== "number" || typeof r.lon !== "number") return null;
  const label = r.formatted || r.name || r.address_line1 || "";
  if (!label) return null;
  const detail = [r.result_type, r.address_line2 || r.category].filter(Boolean).join(" · ");
  return {
    id: r.place_id || `ac-${index}-${r.lat}-${r.lon}`,
    label,
    detail,
    resultType: r.result_type || "place",
    latitude: r.lat,
    longitude: r.lon,
    category: r.category ?? null,
  };
}

/** Real Place Autocomplete: villages, towns, cities, streets, addresses and landmarks. */
export async function autocompletePlaces(
  text: string,
  options: { signal?: AbortSignal; bias?: CoordinatePoint; limit?: number } = {},
): Promise<PlaceSuggestion[]> {
  const query = text.trim();
  if (query.length < 3) return [];
  const cacheKey = `ac:${query.toLowerCase()}:${options.bias ? `${options.bias.latitude.toFixed(2)},${options.bias.longitude.toFixed(2)}` : "none"}`;
  const cached = cacheGet(cacheKey);
  if (cached) return cached;

  const q = new URLSearchParams({
    text: query,
    format: "json",
    limit: String(options.limit ?? 6),
    apiKey: GEOAPIFY_API_KEY,
  });
  if (options.bias) q.set("bias", `proximity:${options.bias.longitude},${options.bias.latitude}`);
  const data = await fetchJson<{ results?: AutocompleteResult[] }>(
    `https://api.geoapify.com/v1/geocode/autocomplete?${q.toString()}`,
    options.signal,
  );
  const items = (data.results || []).map(toSuggestion).filter((s): s is PlaceSuggestion => s !== null);
  cacheSet(cacheKey, items);
  return items;
}

/** Real Geoapify Places lookup for nearby villages and landmarks around the map center. */
export async function nearbyPlaces(
  center: CoordinatePoint,
  radiusMeters: number,
  signal?: AbortSignal,
): Promise<PlaceSuggestion[]> {
  const radius = Math.max(500, Math.min(25000, Math.round(radiusMeters)));
  const cacheKey = `near:${center.latitude.toFixed(3)},${center.longitude.toFixed(3)}:${radius}`;
  const cached = cacheGet(cacheKey);
  if (cached) return cached;

  const q = new URLSearchParams({
    categories: "populated_place,amenity,tourism,building",
    filter: `circle:${center.longitude},${center.latitude},${radius}`,
    limit: "8",
    apiKey: GEOAPIFY_API_KEY,
  });
  const data = await fetchJson<{ features?: PlacesFeature[] }>(
    `https://api.geoapify.com/v2/places?${q.toString()}`,
    signal,
  );
  const items: PlaceSuggestion[] = [];
  for (const [i, f] of (data.features || []).entries()) {
    const p = f.properties || {};
    const coords = f.geometry?.coordinates;
    const lat = p.lat ?? (coords ? coords[1] : undefined);
    const lon = p.lon ?? (coords ? coords[0] : undefined);
    if (typeof lat !== "number" || typeof lon !== "number") continue;
    const label = p.name || p.formatted;
    if (!label) continue;
    items.push({
      id: p.place_id || `place-${i}-${lat}-${lon}`,
      label,
      detail: (p.categories || []).join(" · ").replace(/_/g, " ") || "place",
      resultType: "place",
      latitude: lat,
      longitude: lon,
      category: p.categories?.[0] ?? null,
    });
  }
  cacheSet(cacheKey, items);
  return items;
}
