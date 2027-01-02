"use client";

import type {} from "@geoman-io/leaflet-geoman-free";
import { useEffect, useRef, useState } from "react";
import type * as Leaflet from "leaflet";
import {
  GEOAPIFY_API_KEY,
  MAP_STYLES,
  autocompletePlaces,
  getMapStyle,
  nearbyPlaces,
  parseCoordinateQuery,
  tileUrl,
  type MapStyleId,
  type PlaceSuggestion,
} from "../lib/geoapify";
import type {
  CoordinatePoint,
  FarmZone,
  RobotLocation,
  Selection,
  SensorPosition,
  TwinFarmSummary,
  TwinLayers,
  TwinState,
} from "../types";
import { fmtAgo, fmtTime, fmtVal, formatAreaParts, polygonAreaSqm, polygonIssues, computeBounds, pretty } from "../utils";

type MapTool = "draw" | "add" | "move" | "remove" | "pan";
export type MapTileStatus = "loading" | "available" | "unavailable";

export interface MapOverlays {
  farmLocations: boolean;
  boundary: boolean;
  zones: boolean;
  sensors: boolean;
  robots: boolean;
  history: boolean;
}

const DEFAULT_OVERLAYS: MapOverlays = {
  farmLocations: true,
  boundary: true,
  zones: true,
  sensors: true,
  robots: true,
  history: true,
};

const NO_POINTS: CoordinatePoint[] = [];
const NO_HISTORY: RobotLocation[] = [];
const NO_FARMS: TwinFarmSummary[] = [];
const NO_ZONES: FarmZone[] = [];
const NO_POSITIONS: SensorPosition[] = [];
const NO_ROBOTS: TwinState["robots"] = [];

export interface FarmMapProps {
  mode: "draw" | "view";
  /** Draft vertices (draw mode). Ordered lat/lon, backend remains authoritative. */
  points?: CoordinatePoint[];
  onChange?: (points: CoordinatePoint[]) => void;
  /** Exact saved M07 boundary shown as a separate dashed reference overlay. */
  existingBoundary?: CoordinatePoint[];
  /** Authoritative Digital Twin state (view mode). */
  state?: TwinState | null;
  history?: RobotLocation[];
  layers?: TwinLayers;
  selection?: Selection | null;
  onSelect?: (selection: Selection | null) => void;
  /** Authorized farms from M11; used for farm locations and fit-selected-farm. */
  farms?: TwinFarmSummary[];
  selectedFarmId?: number | null;
  onSelectFarm?: (farmId: number) => void;
  /** Optional real overlays for setup/draw mode from authorized M07/M11 APIs. */
  zones?: FarmZone[] | null;
  sensorPositions?: SensorPosition[] | null;
  robots?: TwinState["robots"] | null;
  className?: string;
  compact?: boolean;
  onMapStatusChange?: (status: MapTileStatus) => void;
}

interface MapRuntime {
  L: typeof Leaflet;
  map: Leaflet.Map;
  tiles: Leaflet.TileLayer;
  draftGroup: Leaflet.LayerGroup;
  savedGroup: Leaflet.LayerGroup;
  zonesGroup: Leaflet.LayerGroup;
  sensorsGroup: Leaflet.LayerGroup;
  robotsGroup: Leaflet.LayerGroup;
  historyGroup: Leaflet.LayerGroup;
  farmsGroup: Leaflet.LayerGroup;
  searchGroup: Leaflet.LayerGroup;
  gpsGroup: Leaflet.LayerGroup;
}

function roundPoint(p: CoordinatePoint): CoordinatePoint {
  return { latitude: Number(p.latitude.toFixed(7)), longitude: Number(p.longitude.toFixed(7)) };
}

function escapeHtml(s: unknown): string {
  return String(s ?? "").replace(/[&<>"']/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c] ?? c
  ));
}

function ringOf(points: CoordinatePoint[]): Array<[number, number]> {
  return points.map((p) => [p.latitude, p.longitude]);
}

function fitPoints(runtime: MapRuntime, points: CoordinatePoint[], maxZoom = 17): void {
  if (!points.length) return;
  const { L, map } = runtime;
  if (points.length === 1) {
    map.setView([points[0].latitude, points[0].longitude], Math.max(map.getZoom(), 17));
    return;
  }
  const bounds = L.latLngBounds(points.map((p) => [p.latitude, p.longitude] as [number, number]));
  if (bounds.isValid()) map.fitBounds(bounds.pad(0.25), { maxZoom, animate: true });
}

/** Real Geoapify-labeled Leaflet map with Geoman polygon drawing and GeoJSON overlays. */
export function FarmMap(props: FarmMapProps) {
  const {
    mode, points = NO_POINTS, onChange, existingBoundary = NO_POINTS, state = null, history = NO_HISTORY,
    layers, selection = null, onSelect, farms = NO_FARMS, selectedFarmId = null, onSelectFarm,
    zones = null, sensorPositions = null, robots = null, className = "", compact = false, onMapStatusChange,
  } = props;

  const canvasRef = useRef<HTMLDivElement | null>(null);
  const runtimeRef = useRef<MapRuntime | null>(null);
  const [runtimeReady, setRuntimeReady] = useState(false);
  const [style, setStyle] = useState<MapStyleId>("osm-bright");
  const [tool, setTool] = useState<MapTool>(mode === "draw" ? "draw" : "pan");
  const [overlays, setOverlays] = useState<MapOverlays>(() => ({
    ...DEFAULT_OVERLAYS,
    ...(layers ? { zones: layers.zones, sensors: layers.sensors, robots: layers.robots, history: layers.history } : {}),
  }));
  const [layersOpen, setLayersOpen] = useState(false);
  const [tilesLoaded, setTilesLoaded] = useState(0);
  const [tilesFailed, setTilesFailed] = useState(0);
  const [searchText, setSearchText] = useState("");
  const [searchResults, setSearchResults] = useState<PlaceSuggestion[]>([]);
  const [searchStatus, setSearchStatus] = useState<"idle" | "loading" | "ready" | "error" | "empty">("idle");
  const [searchError, setSearchError] = useState("");
  const [searchOpen, setSearchOpen] = useState(false);
  const [gpsMessage, setGpsMessage] = useState("");
  const [gpsBusy, setGpsBusy] = useState(false);
  const [cursorGeo, setCursorGeo] = useState<CoordinatePoint | null>(null);
  const [zoomLevel, setZoomLevel] = useState(13);

  const pointsRef = useRef(points);
  const onChangeRef = useRef(onChange);
  const toolRef = useRef(tool);
  const setToolRef = useRef(setTool);
  const onSelectRef = useRef(onSelect);
  const onSelectFarmRef = useRef(onSelectFarm);
  pointsRef.current = points;
  onChangeRef.current = onChange;
  toolRef.current = tool;
  setToolRef.current = setTool;
  onSelectRef.current = onSelect;
  onSelectFarmRef.current = onSelectFarm;

  const activeBoundary = state?.farm.boundary ?? existingBoundary ?? NO_POINTS;
  const activeZones = state?.zones ?? zones ?? NO_ZONES;
  const activeSensors = state?.sensors ?? null;
  const activePositions = sensorPositions ?? NO_POSITIONS;
  const activeRobots = state?.robots ?? robots ?? NO_ROBOTS;
  const activeSelection = selection;

  // Mirror authoritative layer toggles from TwinView without overriding local map toggles.
  useEffect(() => {
    if (!layers) return;
    setOverlays((prev) => ({
      ...prev,
      zones: layers.zones,
      sensors: layers.sensors,
      robots: layers.robots,
      history: layers.history,
    }));
  }, [layers?.zones, layers?.sensors, layers?.robots, layers?.history]);

  // ---- Initialize Leaflet + Geoman (client-only, no SSR window access) ----
  useEffect(() => {
    const el = canvasRef.current;
    if (!el) return;
    let cancelled = false;
    let cleanup: (() => void) | null = null;

    async function init() {
      const L = (await import("leaflet")).default ?? (await import("leaflet"));
      if (cancelled || !canvasRef.current) return;
      // Geoman free UMD bundle expects the global L symbol.
      (window as unknown as { L: typeof Leaflet }).L = L;
      await import("@geoman-io/leaflet-geoman-free");
      if (cancelled || !canvasRef.current) return;

      const savedCenter = state?.farm.centroid ?? farms.find((f) => f.farm_id === selectedFarmId)?.centroid;
      const initial: CoordinatePoint = activeBoundary.length >= 3
        ? (() => { const b = computeBounds(activeBoundary); return { latitude: b.centerLat, longitude: b.centerLon }; })()
        : savedCenter ?? { latitude: 0, longitude: 0 };
      const map = L.map(canvasRef.current, {
        center: [initial.latitude, initial.longitude],
        zoom: activeBoundary.length >= 3 ? 16 : savedCenter ? 13 : 2,
        minZoom: 2,
        maxZoom: 20,
        zoomControl: false,
        attributionControl: false,
        worldCopyJump: true,
        preferCanvas: false,
      });

      const styleDef = getMapStyle(style);
      const tiles = L.tileLayer(tileUrl(style, 13, 0, 0, window.devicePixelRatio > 1), {
        maxZoom: 20,
        maxNativeZoom: 20,
        attribution: styleDef.attribution,
        crossOrigin: true,
      });
      // Replace the placeholder template with a live ZXY template.
      tiles.setUrl(tileUrl(style, "{z}", "{x}", "{y}", window.devicePixelRatio > 1));
      tiles.addTo(map);

      const rt: MapRuntime = {
        L, map, tiles,
        draftGroup: L.layerGroup().addTo(map),
        savedGroup: L.layerGroup().addTo(map),
        zonesGroup: L.layerGroup().addTo(map),
        sensorsGroup: L.layerGroup().addTo(map),
        robotsGroup: L.layerGroup().addTo(map),
        historyGroup: L.layerGroup().addTo(map),
        farmsGroup: L.layerGroup().addTo(map),
        searchGroup: L.layerGroup().addTo(map),
        gpsGroup: L.layerGroup().addTo(map),
      };
      runtimeRef.current = rt;

      tiles.on("tileload", () => { setTilesLoaded((n) => n + 1); setTilesFailed(0); });
      tiles.on("tileerror", () => setTilesFailed((n) => n + 1));
      map.on("zoomend", () => setZoomLevel(map.getZoom()));
      map.on("mousemove", (e: Leaflet.LeafletMouseEvent) => setCursorGeo({ latitude: e.latlng.lat, longitude: e.latlng.lng }));
      map.on("mouseout", () => setCursorGeo(null));

      map.on("click", (e: Leaflet.LeafletMouseEvent) => {
        if (mode === "draw" && toolRef.current === "add") {
          const next = [...pointsRef.current, roundPoint({ latitude: e.latlng.lat, longitude: e.latlng.lng })];
          onChangeRef.current?.(next);
        }
      });

      // Geoman polygon drawing: click/tap corners, click first corner to close; self-intersection disallowed.
      map.on("pm:create", (e: unknown) => {
        const created = e as { layer?: Leaflet.Layer };
        if (!created.layer || !("getLatLngs" in created.layer)) return;
        const poly = created.layer as Leaflet.Polygon;
        map.removeLayer(poly);
        const raw = (poly.getLatLngs() as unknown as Leaflet.LatLng[][])[0] ?? [];
        const pts = raw.map((ll) => roundPoint({ latitude: ll.lat, longitude: ll.lng }));
        if (pts.length > 1) {
          const a = pts[0], b = pts[pts.length - 1];
          if (a.latitude === b.latitude && a.longitude === b.longitude) pts.pop();
        }
        if (pts.length >= 3) {
          onChangeRef.current?.(pts);
          setToolRef.current("move");
        }
      });
      map.on("pm:drawend", () => {
        if (toolRef.current === "draw") setToolRef.current("move");
      });

      setRuntimeReady(true);
      cleanup = () => {
        map.remove();
        runtimeRef.current = null;
      };
    }

    void init();
    return () => {
      cancelled = true;
      cleanup?.();
    };
    // The map instance is created once; subsequent changes update layers via effects.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // ---- Tile style switching ----
  useEffect(() => {
    const rt = runtimeRef.current;
    if (!rt) return;
    const retina = window.devicePixelRatio > 1;
    rt.tiles.setUrl(tileUrl(style, "{z}", "{x}", "{y}", retina));
    setTilesLoaded(0);
    setTilesFailed(0);
  }, [style, runtimeReady]);

  // ---- Geoman draw mode / map interaction tools ----
  useEffect(() => {
    const rt = runtimeRef.current;
    if (!rt || mode !== "draw") return;
    const { map } = rt;
    if (tool === "draw") {
      map.pm.enableDraw("Polygon", {
        allowSelfIntersection: false,
        pathOptions: { color: "#176B45", weight: 2.5, fillColor: "#BAEFCC", fillOpacity: 0.25 },
        templineStyle: { color: "#176B45", weight: 2, dashArray: "6 6" },
        hintlineStyle: { color: "#176B45", weight: 2, dashArray: "6 6" },
      });
    } else {
      map.pm.disableDraw();
    }
    return () => { map.pm.disableDraw(); };
  }, [tool, mode, runtimeReady]);

  // ---- Draft polygon + numbered draggable / removable vertices ----
  useEffect(() => {
    const rt = runtimeRef.current;
    if (!rt || mode !== "draw") return;
    const { L, draftGroup } = rt;
    draftGroup.clearLayers();
    const valid = points.filter((p) => Number.isFinite(p.latitude) && Number.isFinite(p.longitude));
    if (valid.length >= 3) {
      L.polygon(ringOf(valid), {
        color: "#176B45", weight: 2.5, fillColor: "#BAEFCC", fillOpacity: 0.25,
        interactive: false,
      }).addTo(draftGroup);
    } else if (valid.length === 2) {
      L.polyline(ringOf(valid), { color: "#176B45", weight: 2.5, interactive: false }).addTo(draftGroup);
    }
    valid.forEach((p, index) => {
      const marker = L.marker([p.latitude, p.longitude], {
        draggable: tool !== "remove" && tool !== "pan",
        icon: L.divIcon({
          className: "ft-map-vertex",
          html: `<span>${index + 1}</span>`,
          iconSize: [26, 26],
          iconAnchor: [13, 13],
        }),
        zIndexOffset: 500,
        title: `Boundary corner ${index + 1} — drag to move${tool === "remove" ? ", tap to remove" : ""}`,
      });
      marker.on("dragend", () => {
        const ll = marker.getLatLng();
        const next = pointsRef.current.map((v, i) => i === index
          ? roundPoint({ latitude: ll.lat, longitude: ll.lng }) : v);
        onChangeRef.current?.(next);
      });
      marker.on("click", (ev: Leaflet.LeafletMouseEvent) => {
        if (toolRef.current !== "remove") return;
        L.DomEvent.stopPropagation(ev);
        const next = pointsRef.current.filter((_, i) => i !== index);
        onChangeRef.current?.(next);
      });
      marker.addTo(draftGroup);
    });
  }, [points, tool, mode, runtimeReady]);

  // ---- GeoJSON overlays: exact saved boundary, zones, sensors, robots, history, farms ----
  useEffect(() => {
    const rt = runtimeRef.current;
    if (!rt) return;
    const { L, map } = rt;
    const groups = [rt.savedGroup, rt.zonesGroup, rt.sensorsGroup, rt.robotsGroup, rt.historyGroup, rt.farmsGroup];
    groups.forEach((g) => g.clearLayers());

    if (overlays.boundary && activeBoundary.length >= 3) {
      const feature: GeoJSON.Feature<GeoJSON.Polygon> = {
        type: "Feature",
        properties: {
          name: state?.farm.farm_name ?? "Saved farm boundary",
          utara: state?.farm.utara_number ?? null,
          status: state?.farm.status ?? "saved",
          revision: state?.farm.revision ?? null,
          area_acres: state?.farm.area_acres ?? null,
        },
        geometry: { type: "Polygon", coordinates: [ringOf(activeBoundary).map(([lat, lon]) => [lon, lat])] },
      };
      const layer = L.geoJSON(feature, {
        style: { color: "#B7ECEF", weight: 3, dashArray: "7 5", fillColor: "#B7ECEF", fillOpacity: 0.14 },
        onEachFeature: (f, l) => {
          const p = f.properties as Record<string, unknown>;
          l.bindPopup(
            `<b>${escapeHtml(p.name)}</b><br>Utara: ${escapeHtml(p.utara ?? "—")}<br>` +
            `Status: ${escapeHtml(p.status)} · Rev ${escapeHtml(p.revision ?? "—")}<br>` +
            `Area: ${escapeHtml(fmtVal(p.area_acres as number | null, "acres"))}<br>` +
            `${activeBoundary.length} exact WGS84 vertices`,
          );
          if (mode === "view" && state) {
            l.on("click", () => onSelectRef.current?.({ kind: "farm", id: state.farm.farm_id, data: state.farm }));
          }
        },
      });
      layer.addTo(rt.savedGroup);
    }

    if (overlays.zones && activeZones.length) {
      for (const z of activeZones) {
        if (!Array.isArray(z.boundary) || z.boundary.length < 3) continue;
        const feature: GeoJSON.Feature<GeoJSON.Polygon> = {
          type: "Feature",
          properties: { name: z.name, area_acres: z.area_acres, status: z.status, crop: z.crop, zone: z },
          geometry: { type: "Polygon", coordinates: [ringOf(z.boundary).map(([lat, lon]) => [lon, lat])] },
        };
        L.geoJSON(feature, {
          style: { color: "#176B45", weight: 2, fillColor: "#9ED2B1", fillOpacity: 0.22 },
          onEachFeature: (f, l) => {
            const p = f.properties as Record<string, unknown>;
            l.bindTooltip(`${escapeHtml(p.name)} · ${escapeHtml(fmtVal(p.area_acres as number | null, "acres"))}`, { sticky: true });
            l.bindPopup(`<b>${escapeHtml(p.name)}</b><br>Status: ${escapeHtml(p.status)}<br>Crop: ${escapeHtml(p.crop ?? "—")}<br>Area: ${escapeHtml(fmtVal(p.area_acres as number | null, "acres"))}`);
            if (mode === "view" && state) {
              const twinZone = state.zones.find((x) => x.zone_id === z.zone_id);
              if (twinZone) l.on("click", () => onSelectRef.current?.({ kind: "zone", id: twinZone.zone_id, data: twinZone }));
            }
          },
        }).addTo(rt.zonesGroup);
      }
    }

    if (overlays.sensors) {
      const sensorItems = activeSensors
        ? activeSensors.filter((s) => s.position_available && s.latitude !== null && s.longitude !== null)
          .map((s) => ({
            latitude: s.latitude!, longitude: s.longitude!,
            label: s.device_name || s.device_id, id: s.device_id,
            status: s.freshness || (s.online ? "online" : "offline"),
            detail: `${s.device_id} · ${s.farm_zone_name ?? "no zone"} · ${fmtAgo(s.last_reading_at)}`,
            raw: s,
          }))
        : activePositions.map((p) => ({
            latitude: p.latitude, longitude: p.longitude,
            label: p.device_id, id: p.device_id, status: p.status,
            detail: `${p.status} · ${p.farm_zone_id ? `zone #${p.farm_zone_id}` : "no zone"} · ${fmtTime(p.updated_at)}`,
            raw: p as unknown,
          }));
      for (const s of sensorItems) {
        const tone = String(s.status).toLowerCase();
        const color = ["online", "fresh", "verified"].includes(tone) ? "#176B45"
          : ["stale", "draft"].includes(tone) ? "#B7791F" : "#8A8D86";
        const feature: GeoJSON.Feature<GeoJSON.Point> = {
          type: "Feature",
          properties: { label: s.label, status: s.status, detail: s.detail },
          geometry: { type: "Point", coordinates: [s.longitude, s.latitude] },
        };
        L.geoJSON(feature, {
          pointToLayer: (_f, latlng) => L.circleMarker(latlng, {
            radius: 8, color: "#123B2A", weight: 2, fillColor: color, fillOpacity: 0.95,
          }),
          onEachFeature: (f, l) => {
            const p = f.properties as Record<string, unknown>;
            l.bindTooltip(`Sensor ${escapeHtml(p.label)}`, { direction: "top", offset: [0, -8] });
            l.bindPopup(`<b>Sensor: ${escapeHtml(p.label)}</b><br>${escapeHtml(p.detail)}<br>Freshness: ${escapeHtml(p.status)}`);
            if (mode === "view" && state) {
              const sensor = state.sensors.find((x) => x.device_id === s.id);
              if (sensor) l.on("click", () => onSelectRef.current?.({ kind: "sensor", id: sensor.device_id, data: sensor }));
            }
          },
        }).addTo(rt.sensorsGroup);
      }
    }

    if (overlays.robots) {
      for (const r of activeRobots) {
        const gps = "gps" in r ? r.gps : null;
        if (!gps || !gps.location_available || gps.latitude === null || gps.longitude === null) continue;
        const freshness = gps.freshness || "unknown";
        const color = ["fresh", "online", "live"].includes(String(freshness).toLowerCase()) ? "#0E8A6E"
          : String(freshness).toLowerCase() === "stale" ? "#B7791F" : "#9A3F3F";
        const feature: GeoJSON.Feature<GeoJSON.Point> = {
          type: "Feature",
          properties: {
            name: r.name, uid: r.robot_uid, online: r.online, freshness,
            accuracy: gps.accuracy_meters, last: gps.device_timestamp || gps.received_at,
            fix: gps.fix_quality,
          },
          geometry: { type: "Point", coordinates: [gps.longitude, gps.latitude] },
        };
        L.geoJSON(feature, {
          pointToLayer: (_f, latlng) => L.circleMarker(latlng, {
            radius: 10, color: "#123B2A", weight: 2.5, fillColor: color, fillOpacity: 0.95,
          }),
          onEachFeature: (f, l) => {
            const p = f.properties as Record<string, unknown>;
            l.bindTooltip(`Robot ${escapeHtml(p.name)}`, { direction: "top", offset: [0, -10] });
            l.bindPopup(
              `<b>Robot: ${escapeHtml(p.name)}</b> (${escapeHtml(p.uid)})<br>` +
              `Connection: ${p.online ? "online" : "offline"} · GPS: ${escapeHtml(p.freshness)}<br>` +
              `Last update: ${escapeHtml(fmtAgo(p.last as string | null))} (${escapeHtml(fmtTime(p.last as string | null))})<br>` +
              `Accuracy: ${escapeHtml(fmtVal(p.accuracy as number | null, "m"))} · Fix: ${escapeHtml(p.fix ?? "—")}`,
            );
            if (mode === "view" && state) {
              l.on("click", () => onSelectRef.current?.({ kind: "robot", id: r.robot_uid, data: r }));
            }
          },
        }).addTo(rt.robotsGroup);
      }
    }

    if (overlays.history && history.length >= 2) {
      const coords = history
        .filter((h) => Number.isFinite(h.latitude) && Number.isFinite(h.longitude))
        .sort((a, b) => Date.parse(a.device_timestamp) - Date.parse(b.device_timestamp))
        .map((h) => [h.longitude, h.latitude] as [number, number]);
      if (coords.length >= 2) {
        const feature: GeoJSON.Feature<GeoJSON.LineString> = {
          type: "Feature",
          properties: { count: coords.length },
          geometry: { type: "LineString", coordinates: coords },
        };
        L.geoJSON(feature, {
          style: { color: "#176B45", weight: 2.5, opacity: 0.7, dashArray: "4 6" },
          onEachFeature: (_f, l) => l.bindTooltip(`${coords.length} recorded GPS fixes (real)`, { sticky: true }),
        }).addTo(rt.historyGroup);
      }
    }

    if (overlays.farmLocations && farms.length) {
      for (const f of farms) {
        const c = f.centroid ?? (f.farm_id === state?.farm.farm_id ? state?.farm.centroid : null);
        if (!c) continue;
        const point: GeoJSON.Feature<GeoJSON.Point> = {
          type: "Feature",
          properties: { name: f.farm_name, utara: f.utara_number, area: f.area_acres, status: f.status, farm_id: f.farm_id },
          geometry: { type: "Point", coordinates: [c.longitude, c.latitude] },
        };
        L.geoJSON(point, {
          pointToLayer: (_p, latlng) => L.circleMarker(latlng, {
            radius: 7, color: "#FEFCF6", weight: 2, fillColor: "#123B2A", fillOpacity: 0.95,
          }),
          onEachFeature: (feat, l) => {
            const p = feat.properties as Record<string, unknown>;
            l.bindPopup(
              `<b>${escapeHtml(p.name)}</b> (#${escapeHtml(p.farm_id)})<br>` +
              `Utara: ${escapeHtml(p.utara ?? "—")}<br>Area: ${escapeHtml(fmtVal(p.area as number | null, "acres"))}<br>` +
              `Status: ${escapeHtml(p.status)} · Rev ${escapeHtml(f.revision)}`,
            );
            l.bindTooltip(String(p.name), { direction: "top", offset: [0, -8] });
            l.on("click", () => onSelectFarmRef.current?.(f.farm_id));
          },
        }).addTo(rt.farmsGroup);
      }
    }

    // Highlight selected entity from TwinView inspector.
    if (activeSelection && mode === "view") {
      let sel: CoordinatePoint | null = null;
      if (activeSelection.kind === "sensor" && activeSelection.data.position_available
        && activeSelection.data.latitude !== null && activeSelection.data.longitude !== null) {
        sel = { latitude: activeSelection.data.latitude, longitude: activeSelection.data.longitude };
      } else if (activeSelection.kind === "robot" && activeSelection.data.gps.location_available
        && activeSelection.data.gps.latitude !== null && activeSelection.data.gps.longitude !== null) {
        sel = { latitude: activeSelection.data.gps.latitude, longitude: activeSelection.data.gps.longitude };
      } else if (activeSelection.kind === "farm" && activeSelection.data.centroid) {
        sel = activeSelection.data.centroid;
      }
      if (sel) {
        L.circleMarker([sel.latitude, sel.longitude], {
          radius: 18, color: "#B7ECEF", weight: 3, fillOpacity: 0, interactive: false,
        }).addTo(rt.savedGroup);
      }
    }
  }, [runtimeReady, overlays, activeBoundary, activeZones, activeSensors, activePositions, activeRobots,
    history, farms, state, mode, activeSelection]);

  // ---- Fit exact saved boundary once when authoritative geometry first arrives ----
  const lastBoundaryFitRef = useRef<string | null>(null);
  useEffect(() => {
    const rt = runtimeRef.current;
    if (!rt || activeBoundary.length < 3 || mode !== "draw") return;
    const key = `${activeBoundary.length}:${activeBoundary[0].latitude.toFixed(5)},${activeBoundary[0].longitude.toFixed(5)}`;
    const draftMatchesSaved = points.length === activeBoundary.length
      && points.every((p, i) => p.latitude === activeBoundary[i].latitude && p.longitude === activeBoundary[i].longitude);
    if (draftMatchesSaved && lastBoundaryFitRef.current !== key) {
      lastBoundaryFitRef.current = key;
      fitPoints(rt, activeBoundary, 17);
    }
  }, [activeBoundary, points, mode, runtimeReady]);

  // ---- Fit selected farm when selection changes in view mode ----
  const lastFitRef = useRef<number | null>(null);
  useEffect(() => {
    const rt = runtimeRef.current;
    if (!rt || mode !== "view" || selectedFarmId === null || lastFitRef.current === selectedFarmId) return;
    lastFitRef.current = selectedFarmId;
    if (state && state.farm.farm_id === selectedFarmId && state.farm.boundary.length >= 3) {
      fitPoints(rt, state.farm.boundary);
    } else {
      const f = farms.find((x) => x.farm_id === selectedFarmId);
      if (f?.centroid) rt.map.setView([f.centroid.latitude, f.centroid.longitude], 16);
    }
  }, [selectedFarmId, state, farms, mode, runtimeReady]);

  // ---- Search: debounced, cancellable, rate-limited, real Geoapify results ----
  useEffect(() => {
    const query = searchText.trim();
    if (query.length < 3) {
      setSearchResults([]);
      setSearchStatus(query ? "empty" : "idle");
      setSearchError("");
      return;
    }
    const coord = parseCoordinateQuery(query);
    if (coord) {
      setSearchResults([{
        id: `coord:${coord.latitude},${coord.longitude}`,
        label: `${coord.latitude.toFixed(6)}, ${coord.longitude.toFixed(6)}`,
        detail: "Decimal degrees (WGS84) coordinate",
        resultType: "coordinates",
        latitude: coord.latitude,
        longitude: coord.longitude,
      }]);
      setSearchStatus("ready");
      setSearchError("");
      return;
    }
    if (!GEOAPIFY_API_KEY) {
      setSearchResults([]);
      setSearchStatus("error");
      setSearchError("Geoapify API key is not configured. Set NEXT_PUBLIC_GEOAPIFY_API_KEY in frontend/.env.local.");
      return;
    }
    const controller = new AbortController();
    setSearchStatus("loading");
    setSearchError("");
    const timer = window.setTimeout(() => {
      const rt = runtimeRef.current;
      const center = rt ? { latitude: rt.map.getCenter().lat, longitude: rt.map.getCenter().lng } : undefined;
      void autocompletePlaces(query, { signal: controller.signal, bias: center })
        .then((items) => {
          if (controller.signal.aborted) return;
          setSearchResults(items);
          setSearchStatus(items.length ? "ready" : "empty");
          setSearchOpen(true);
        })
        .catch((err: unknown) => {
          if (controller.signal.aborted || (err instanceof DOMException && err.name === "AbortError")) return;
          setSearchResults([]);
          setSearchStatus("error");
          setSearchError(err instanceof Error ? err.message : "Place search failed.");
        });
    }, 300);
    return () => { window.clearTimeout(timer); controller.abort(); };
  }, [searchText]);

  function selectPlace(place: PlaceSuggestion) {
    const rt = runtimeRef.current;
    if (!rt) return;
    const { L, map, searchGroup } = rt;
    searchGroup.clearLayers();
    L.circleMarker([place.latitude, place.longitude], {
      radius: 9, color: "#FEFCF6", weight: 2.5, fillColor: "#176B45", fillOpacity: 1,
    }).bindPopup(`<b>${escapeHtml(place.label)}</b><br>${escapeHtml(place.detail || pretty(place.resultType))}<br>${place.latitude.toFixed(6)}, ${place.longitude.toFixed(6)}`)
      .addTo(searchGroup);
    map.flyTo([place.latitude, place.longitude], Math.max(map.getZoom(), 16), { duration: 0.8 });
    searchGroup.eachLayer((l) => { if ("openPopup" in l && typeof l.openPopup === "function") l.openPopup(); });
    setSearchOpen(false);
  }

  async function findNearbyPlaces() {
    const rt = runtimeRef.current;
    if (!rt) return;
    const center = { latitude: rt.map.getCenter().lat, longitude: rt.map.getCenter().lng };
    setSearchStatus("loading");
    setSearchError("");
    try {
      const radius = Math.max(500, Math.min(15000, rt.map.getZoom() >= 15 ? 3000 : 12000));
      const items = await nearbyPlaces(center, radius);
      setSearchResults(items);
      setSearchStatus(items.length ? "ready" : "empty");
      setSearchOpen(true);
    } catch (err) {
      setSearchResults([]);
      setSearchStatus("error");
      setSearchError(err instanceof Error ? err.message : "Nearby place lookup failed.");
    }
  }

  function locateMe() {
    if (!("geolocation" in navigator)) {
      setGpsMessage("Browser geolocation is unavailable. Search by village/address or enter surveyed coordinates instead.");
      return;
    }
    setGpsBusy(true);
    setGpsMessage("");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const rt = runtimeRef.current;
        const p = { latitude: pos.coords.latitude, longitude: pos.coords.longitude };
        if (rt) {
          const { L, gpsGroup, map } = rt;
          gpsGroup.clearLayers();
          L.circleMarker([p.latitude, p.longitude], {
            radius: 10, color: "#123B2A", weight: 2, fillColor: "#176B45", fillOpacity: 0.8,
          }).bindPopup(`Your GPS position<br>${p.latitude.toFixed(6)}, ${p.longitude.toFixed(6)} (±${Math.round(pos.coords.accuracy)} m)`)
            .addTo(gpsGroup);
          map.flyTo([p.latitude, p.longitude], Math.max(map.getZoom(), 17), { duration: 0.8 });
        }
        if (mode === "draw" && toolRef.current === "add") {
          onChangeRef.current?.([...pointsRef.current, roundPoint(p)]);
        }
        setGpsMessage(`GPS fix: ${p.latitude.toFixed(6)}, ${p.longitude.toFixed(6)} (±${Math.round(pos.coords.accuracy)} m).`);
        setGpsBusy(false);
      },
      (err) => {
        setGpsMessage(`GPS unavailable: ${err.message}`);
        setGpsBusy(false);
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 },
    );
  }

  function fitSelected() {
    const rt = runtimeRef.current;
    if (!rt) return;
    if (mode === "draw" && points.length >= 3) { fitPoints(rt, points); return; }
    if (activeBoundary.length >= 3) { fitPoints(rt, activeBoundary); return; }
    const f = farms.find((x) => x.farm_id === selectedFarmId);
    if (f?.centroid) rt.map.setView([f.centroid.latitude, f.centroid.longitude], 16);
  }

  function zoomBy(delta: number) {
    runtimeRef.current?.map.setZoom(runtimeRef.current.map.getZoom() + delta);
  }

  const issues = mode === "draw" && points.length ? polygonIssues(points) : [];
  const validForArea = points.filter((p) => Number.isFinite(p.latitude) && Number.isFinite(p.longitude));
  const area = validForArea.length >= 3 ? polygonAreaSqm(validForArea, computeBounds(validForArea)) : null;
  const areaParts = formatAreaParts(area);
  const currentStyle = getMapStyle(style);
  const keyMissing = !GEOAPIFY_API_KEY;
  const tileFailure = tilesFailed > 0 && tilesLoaded === 0;

  useEffect(() => {
    if (!runtimeReady) return;
    onMapStatusChange?.(keyMissing ? "unavailable" : tilesLoaded > 0 ? "available" : tileFailure ? "unavailable" : "loading");
  }, [runtimeReady, keyMissing, tilesLoaded, tileFailure, onMapStatusChange]);

  const toolHint = mode === "view"
    ? "Real Geoapify labeled basemap · click overlays to inspect · use Search for villages, streets and landmarks"
    : tool === "draw"
      ? "Geoman drawing: click or tap to place corners, then click the first corner to close (self-intersections blocked)"
      : tool === "add"
        ? "Click or tap the map to append a boundary corner · drag numbered corners to move them"
        : tool === "remove"
          ? "Tap a numbered corner to remove it"
          : "Drag to pan · scroll or +/− to zoom · drag numbered corners to adjust the boundary";

  return (
    <div className={`ft-map ${compact ? "ft-map-compact" : ""} ${className}`.trim()}>
      <div className="ft-map-search" role="search">
        <span className="ft-map-search-icon" aria-hidden="true">⌕</span>
        <input
          type="search"
          value={searchText}
          onChange={(e) => { setSearchText(e.target.value); setSearchOpen(true); }}
          onFocus={() => { if (searchResults.length || searchStatus === "error") setSearchOpen(true); }}
          onKeyDown={(e) => {
            if (e.key === "Escape") { setSearchOpen(false); setSearchText(""); setSearchResults([]); }
            if (e.key === "Enter" && searchResults.length && searchStatus === "ready") { e.preventDefault(); selectPlace(searchResults[0]); }
          }}
          aria-label="Search villages, towns, streets, landmarks or coordinates"
          placeholder="Search village, town, street, landmark or lat, lon…"
          autoComplete="off"
        />
        {searchText && (
          <button type="button" className="ft-map-search-btn" aria-label="Clear search"
            onClick={() => { setSearchText(""); setSearchResults([]); setSearchStatus("idle"); setSearchError(""); setSearchOpen(false); }}>×</button>
        )}
        <button type="button" className="ft-map-search-btn ft-map-nearby" onClick={() => void findNearbyPlaces()}
          title="Find real villages and landmarks near the map center">Nearby</button>
        {searchOpen && (searchResults.length > 0 || searchStatus === "error" || searchStatus === "empty" || searchStatus === "loading") && (
          <div className="ft-map-results" role="listbox" aria-label="Place search results">
            {searchStatus === "loading" && <div className="ft-map-result-empty">Searching Geoapify…</div>}
            {searchStatus === "empty" && <div className="ft-map-result-empty">No matching villages, addresses or landmarks found.</div>}
            {searchStatus === "error" && <div className="ft-map-result-error" role="alert">{searchError}</div>}
            {searchResults.map((r) => (
              <button key={r.id} type="button" role="option" aria-selected={false} className="ft-map-result"
                onClick={() => selectPlace(r)}>
                <b>{r.label}</b>
                <span className="muted small">{r.detail || pretty(r.resultType)} · {r.latitude.toFixed(5)}, {r.longitude.toFixed(5)}</span>
              </button>
            ))}
          </div>
        )}
      </div>

      <div className="ft-map-toolbar" role="toolbar" aria-label="Map controls">
        {mode === "draw" && (
          <>
            <div className="segmented" role="group" aria-label="Boundary drawing tools">
              {([
                ["draw", "Draw polygon"], ["add", "Add point"], ["move", "Move points"],
                ["remove", "Remove point"], ["pan", "Pan"],
              ] as Array<[MapTool, string]>).map(([k, label]) => (
                <button key={k} type="button" className={tool === k ? "active" : ""} onClick={() => setTool(k)}>{label}</button>
              ))}
            </div>
            <button type="button" className="btn ghost small" disabled={!points.length}
              onClick={() => onChange?.(points.slice(0, -1))}>Undo</button>
            <button type="button" className="btn ghost small" disabled={!points.length}
              onClick={() => onChange?.([])}>Clear</button>
          </>
        )}
        <button type="button" className="btn secondary small" disabled={gpsBusy} onClick={locateMe}>
          {gpsBusy ? "Locating…" : "My location"}
        </button>
        <button type="button" className="btn outline small" onClick={fitSelected}>Fit farm</button>
        <label className="inline-field ft-map-style">
          <span>Map</span>
          <select value={style} onChange={(e) => setStyle(e.target.value as MapStyleId)} aria-label="Basemap style">
            {MAP_STYLES.map((s) => <option key={s.id} value={s.id}>{s.label}</option>)}
          </select>
        </label>
        <div className="ft-map-zoom" role="group" aria-label="Zoom controls">
          <button type="button" aria-label="Zoom in" onClick={() => zoomBy(1)}>+</button>
          <button type="button" aria-label="Zoom out" onClick={() => zoomBy(-1)}>−</button>
        </div>
        <button type="button" className={`btn ghost small ${layersOpen ? "active" : ""}`}
          aria-expanded={layersOpen} onClick={() => setLayersOpen((v) => !v)}>Layers</button>
      </div>

      {layersOpen && (
        <div className="ft-map-layers" role="group" aria-label="Map overlay visibility">
          {(Object.keys(overlays) as Array<keyof MapOverlays>).map((key) => (
            <label key={key} className="toggle-chip">
              <input type="checkbox" checked={overlays[key]} onChange={() => setOverlays((p) => ({ ...p, [key]: !p[key] }))} />
              {key === "farmLocations" ? "Farm locations"
                : key === "boundary" ? "Saved boundary"
                  : key === "robots" ? "Robot GPS" : pretty(key)}
            </label>
          ))}
        </div>
      )}

      <div className={`ft-map-canvas ${mode === "draw" ? `tool-${tool}` : ""}`} ref={canvasRef}
        role="application" aria-label="Geoapify real-world farm map" />

      <div className="ft-map-footer">
        <span className="ft-map-hint">{toolHint}{cursorGeo && ` · ${cursorGeo.latitude.toFixed(5)}, ${cursorGeo.longitude.toFixed(5)} · z${zoomLevel}`}</span>
        <span className="ft-map-attribution">
          Powered by <a href="https://www.geoapify.com/" target="_blank" rel="noopener noreferrer">Geoapify</a>
          {" | "}
          {currentStyle.requiresOpenMapTiles && (
            <><a href="https://openmaptiles.org/" target="_blank" rel="noopener noreferrer">© OpenMapTiles</a> </>
          )}
          <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">© OpenStreetMap</a> contributors
        </span>
      </div>

      {(keyMissing || tileFailure) && (
        <p className="error-banner small" role="alert">
          {keyMissing
            ? "Geoapify API key is not configured. Set NEXT_PUBLIC_GEOAPIFY_API_KEY in frontend/.env.local to load labeled map tiles and place search. Coordinate entry remains available."
            : "Geoapify tiles could not be loaded (network issue, key restriction or daily quota). Check your Geoapify project; no placeholder labels are shown."}
        </p>
      )}
      {gpsMessage && <p className="muted small" role="status">{gpsMessage}</p>}

      {mode === "draw" && (
        <div className="map-metrics">
          <span>Vertices: <b>{validForArea.length}</b> / minimum 4</span>
          <span>Area: <b>{areaParts.hectares}</b> · <b>{areaParts.acres}</b></span>
          <span className="muted">{areaParts.sqm}</span>
          {issues.length > 0 && <span className="ft-map-issue" role="status">{issues[0]}</span>}
        </div>
      )}
    </div>
  );
}
