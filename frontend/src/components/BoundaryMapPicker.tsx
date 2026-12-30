import { useCallback, useEffect, useMemo, useRef, useState, type PointerEvent as ReactPointerEvent } from "react";
import type { CoordinatePoint } from "../types";
import { computeBounds, fmtVal, polygonAreaSqm } from "../utils";

const TILE = 256;
const MAX_LAT = 85.05112878;
type Tool = "pan" | "draw" | "remove";
type BaseLayer = "satellite" | "streets";

interface Center { lat: number; lon: number }
interface TilePos { tx: number; ty: number; x: number; y: number; key: string }

interface Props {
  points: CoordinatePoint[];
  onChange: (points: CoordinatePoint[]) => void;
  existingBoundary: CoordinatePoint[];
}

function clampLat(lat: number): number { return Math.max(-MAX_LAT, Math.min(MAX_LAT, lat)); }
function clampZoom(z: number): number { return Math.max(2, Math.min(19, z)); }

function worldPx(lat: number, lon: number, zoom: number): { x: number; y: number } {
  const scale = TILE * Math.pow(2, zoom);
  const clamped = clampLat(lat);
  const rad = (clamped * Math.PI) / 180;
  return {
    x: ((lon + 180) / 360) * scale,
    y: ((1 - Math.log(Math.tan(rad) + 1 / Math.cos(rad)) / Math.PI) / 2) * scale,
  };
}

function geoPx(x: number, y: number, zoom: number): CoordinatePoint {
  const scale = TILE * Math.pow(2, zoom);
  const lon = (x / scale) * 360 - 180;
  const n = Math.PI * (1 - (2 * y) / scale);
  return { latitude: clampLat((180 / Math.PI) * Math.atan(Math.sinh(n))), longitude: lon };
}

function tileUrl(base: BaseLayer, z: number, tx: number, ty: number): string {
  if (base === "satellite") {
    return `https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/${z}/${ty}/${tx}`;
  }
  return `https://tile.openstreetmap.org/${z}/${tx}/${ty}.png`;
}

/** Interactive Web Mercator satellite map for drawing real GPS farm boundaries. */
export function BoundaryMapPicker({ points, onChange, existingBoundary }: Props) {
  const initialCenter = useMemo<Center>(() => {
    if (existingBoundary.length >= 3) {
      const b = computeBounds(existingBoundary);
      return { lat: b.centerLat, lon: b.centerLon };
    }
    return { lat: 20, lon: 0 };
  }, [existingBoundary]);

  const [center, setCenter] = useState<Center>(initialCenter);
  const [zoom, setZoom] = useState(() => (existingBoundary.length >= 3 ? 17 : 13));
  const [tool, setTool] = useState<Tool>("draw");
  const [base, setBase] = useState<BaseLayer>("satellite");
  const [size, setSize] = useState({ w: 720, h: 450 });
  const [tileError, setTileError] = useState(false);
  const [gpsFix, setGpsFix] = useState<CoordinatePoint | null>(null);
  const [gpsMessage, setGpsMessage] = useState("");
  const [gpsBusy, setGpsBusy] = useState(false);
  const [jumpLat, setJumpLat] = useState("");
  const [jumpLon, setJumpLon] = useState("");
  const [jumpError, setJumpError] = useState("");
  const [cursor, setCursor] = useState<{ x: number; y: number } | null>(null);

  const wrapRef = useRef<HTMLDivElement | null>(null);
  const dragRef = useRef<{ startX: number; startY: number; originX: number; originY: number; moved: boolean } | null>(null);

  useEffect(() => {
    const el = wrapRef.current;
    if (!el || typeof ResizeObserver === "undefined") return;
    const ro = new ResizeObserver((entries) => {
      const r = entries[0]?.contentRect;
      if (r && r.width > 0 && r.height > 0) setSize({ w: r.width, h: r.height });
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const centerPx = useMemo(() => worldPx(center.lat, center.lon, zoom), [center, zoom]);
  const origin = useMemo(
    () => ({ x: centerPx.x - size.w / 2, y: centerPx.y - size.h / 2 }),
    [centerPx, size],
  );

  const tiles = useMemo<TilePos[]>(() => {
    const maxTile = Math.pow(2, zoom);
    const x0 = Math.floor(origin.x / TILE);
    const x1 = Math.floor((origin.x + size.w) / TILE);
    const y0 = Math.max(0, Math.floor(origin.y / TILE));
    const y1 = Math.min(maxTile - 1, Math.floor((origin.y + size.h) / TILE));
    const list: TilePos[] = [];
    for (let ty = y0; ty <= y1; ty++) {
      for (let tx = x0; tx <= x1; tx++) {
        const wrapped = ((tx % maxTile) + maxTile) % maxTile;
        list.push({
          tx: wrapped, ty, x: tx * TILE - origin.x, y: ty * TILE - origin.y,
          key: `${zoom}-${wrapped}-${ty}-${tx}`,
        });
      }
    }
    return list;
  }, [origin, size, zoom]);

  const toScreen = useCallback((p: CoordinatePoint): [number, number] => {
    const wp = worldPx(p.latitude, p.longitude, zoom);
    return [wp.x - origin.x, wp.y - origin.y];
  }, [origin, zoom]);

  const fromScreen = useCallback((x: number, y: number): CoordinatePoint =>
    geoPx(origin.x + x, origin.y + y, zoom), [origin, zoom]);

  const validPoints = points.filter((p) => Number.isFinite(p.latitude) && Number.isFinite(p.longitude));
  const area = validPoints.length >= 3 ? polygonAreaSqm(validPoints, computeBounds(validPoints)) : null;

  const draftPoints = points.map((p, i) => {
    if (!Number.isFinite(p.latitude) || !Number.isFinite(p.longitude)) return null;
    const [x, y] = toScreen(p);
    return { x, y, index: i };
  }).filter((v): v is { x: number; y: number; index: number } => v !== null);

  const savedPoints = existingBoundary.map((p) => toScreen(p));

  function addPoint(p: CoordinatePoint) {
    onChange([...points, { latitude: Number(p.latitude.toFixed(7)), longitude: Number(p.longitude.toFixed(7)) }]);
  }

  function removeVertex(index: number) {
    if (index >= 0 && index < points.length) onChange(points.filter((_, i) => i !== index));
  }

  function localCoords(e: ReactPointerEvent<HTMLDivElement>) {
    const rect = e.currentTarget.getBoundingClientRect();
    return { x: e.clientX - rect.left, y: e.clientY - rect.top };
  }

  function onPointerDown(e: ReactPointerEvent<HTMLDivElement>) {
    if (e.button !== 0 && e.pointerType === "mouse") return;
    const { x, y } = localCoords(e);
    dragRef.current = { startX: x, startY: y, originX: origin.x, originY: origin.y, moved: false };
    try { e.currentTarget.setPointerCapture(e.pointerId); } catch { /* synthetic or unsupported capture */ }
  }

  function onPointerMove(e: ReactPointerEvent<HTMLDivElement>) {
    const { x, y } = localCoords(e);
    setCursor({ x, y });
    const drag = dragRef.current;
    if (!drag) return;
    const dx = x - drag.startX;
    const dy = y - drag.startY;
    if (Math.hypot(dx, dy) > 5) drag.moved = true;
    if (drag.moved && (tool !== "draw" || e.buttons === 1 || e.pointerType !== "mouse")) {
      const next = geoPx(drag.originX - dx + size.w / 2, drag.originY - dy + size.h / 2, zoom);
      setCenter({ lat: next.latitude, lon: next.longitude });
    }
  }

  function onPointerUp(e: ReactPointerEvent<HTMLDivElement>) {
    const drag = dragRef.current;
    dragRef.current = null;
    if (!drag || drag.moved) return;
    const { x, y } = localCoords(e);
    if (tool === "draw") {
      addPoint(fromScreen(x, y));
    } else if (tool === "remove") {
      let nearest = -1;
      let best = 24;
      draftPoints.forEach((p) => {
        const dist = Math.hypot(p.x - x, p.y - y);
        if (dist < best) { best = dist; nearest = p.index; }
      });
      if (nearest >= 0) removeVertex(nearest);
    }
  }

  // Wheel zoom (non-passive listener so page does not scroll while zooming)
  useEffect(() => {
    const el = wrapRef.current;
    if (!el) return;
    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      setZoom((z) => clampZoom(z + (e.deltaY < 0 ? 1 : -1)));
    };
    el.addEventListener("wheel", onWheel, { passive: false });
    return () => el.removeEventListener("wheel", onWheel);
  }, []);

  function panBy(dx: number, dy: number) {
    const next = geoPx(centerPx.x + dx, centerPx.y + dy, zoom);
    setCenter({ lat: next.latitude, lon: next.longitude });
  }

  function onKeyDown(e: React.KeyboardEvent<HTMLDivElement>) {
    const step = 60;
    if (e.key === "ArrowLeft") { panBy(-step, 0); e.preventDefault(); }
    else if (e.key === "ArrowRight") { panBy(step, 0); e.preventDefault(); }
    else if (e.key === "ArrowUp") { panBy(0, -step); e.preventDefault(); }
    else if (e.key === "ArrowDown") { panBy(0, step); e.preventDefault(); }
    else if (e.key === "+" || e.key === "=") { setZoom((z) => clampZoom(z + 1)); e.preventDefault(); }
    else if (e.key === "-") { setZoom((z) => clampZoom(z - 1)); e.preventDefault(); }
    else if (e.key === "Enter" && tool === "draw") { addPoint(fromScreen(size.w / 2, size.h / 2)); e.preventDefault(); }
    else if (e.key === "Backspace" && tool === "draw" && points.length) {
      onChange(points.slice(0, -1)); e.preventDefault();
    }
  }

  function useGps(asVertex: boolean) {
    if (!("geolocation" in navigator)) {
      setGpsMessage("Browser geolocation is unavailable. Enter surveyed coordinates instead.");
      return;
    }
    setGpsBusy(true);
    setGpsMessage("");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const p = { latitude: pos.coords.latitude, longitude: pos.coords.longitude };
        setGpsFix(p);
        setCenter({ lat: p.latitude, lon: p.longitude });
        setZoom((z) => Math.max(z, 17));
        if (asVertex) addPoint(p);
        setGpsMessage(asVertex
          ? `GPS fix added as vertex #${points.length + 1} (±${Math.round(pos.coords.accuracy)} m).`
          : `Map centered on your GPS position (±${Math.round(pos.coords.accuracy)} m).`);
        setGpsBusy(false);
      },
      (err) => {
        setGpsMessage(`GPS unavailable: ${err.message}`);
        setGpsBusy(false);
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 },
    );
  }

  function jumpToCoords() {
    const lat = Number(jumpLat);
    const lon = Number(jumpLon);
    if (!Number.isFinite(lat) || !Number.isFinite(lon) || lat < -90 || lat > 90 || lon < -180 || lon > 180) {
      setJumpError("Enter valid latitude (-90…90) and longitude (-180…180).");
      return;
    }
    setJumpError("");
    setCenter({ lat, lon });
    setZoom((z) => Math.max(z, 17));
  }

  const cursorGeo = cursor ? fromScreen(cursor.x, cursor.y) : null;
  const attribution = base === "satellite"
    ? "Imagery © Esri, Maxar, Earthstar Geographics"
    : "© OpenStreetMap contributors";

  return (
    <div className="satellite-map-wrap">
      <div className="satellite-toolbar" role="toolbar" aria-label="Map tools">
        <div className="segmented" role="group" aria-label="Drawing tool">
          <button type="button" className={tool === "draw" ? "active" : ""} onClick={() => setTool("draw")}>Draw points</button>
          <button type="button" className={tool === "remove" ? "active" : ""} onClick={() => setTool("remove")}>Remove point</button>
          <button type="button" className={tool === "pan" ? "active" : ""} onClick={() => setTool("pan")}>Pan map</button>
        </div>
        <button type="button" className="btn secondary small" disabled={gpsBusy} onClick={() => useGps(false)}>
          {gpsBusy ? "Locating…" : "Use my GPS"}
        </button>
        {gpsFix && tool === "draw" && (
          <button type="button" className="btn outline small" onClick={() => useGps(true)}>Add GPS as point</button>
        )}
        <button type="button" className="btn ghost small" disabled={!points.length} onClick={() => onChange(points.slice(0, -1))}>Undo point</button>
        <button type="button" className="btn ghost small" disabled={!points.length} onClick={() => onChange([])}>Clear points</button>
        <label className="inline-field">
          <span>Base</span>
          <select value={base} onChange={(e) => { setBase(e.target.value as BaseLayer); setTileError(false); }}>
            <option value="satellite">Satellite</option>
            <option value="streets">Streets</option>
          </select>
        </label>
      </div>

      <div
        ref={wrapRef}
        className={`satellite-canvas mode-${tool}`}
        role="application"
        tabIndex={0}
        aria-label="Satellite farm boundary map. In Draw points mode, click or tap to add boundary vertices. Drag to pan. Arrow keys pan, plus and minus zoom, Enter adds a point at map center, Backspace removes the last point."
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        onPointerCancel={() => { dragRef.current = null; }}
        onPointerLeave={() => setCursor(null)}
        onKeyDown={onKeyDown}
      >
        <div className="satellite-grid" aria-hidden="true" />
        <div className="satellite-tiles" aria-hidden="true">
          {tiles.map((t) => (
            <img
              key={t.key}
              className="satellite-tile"
              src={tileUrl(base, zoom, t.tx, t.ty)}
              style={{ left: t.x, top: t.y }}
              alt=""
              draggable={false}
              onError={() => setTileError(true)}
            />
          ))}
        </div>
        <div className="satellite-overlay" aria-hidden="true">
          <svg viewBox={`0 0 ${size.w} ${size.h}`} preserveAspectRatio="none">
            {savedPoints.length >= 3 && (
              <polygon
                points={savedPoints.map((p) => p.join(",")).join(" ")}
                fill="rgba(183,236,239,0.12)"
                stroke="#B7ECEF"
                strokeWidth="2"
                strokeDasharray="7 5"
              />
            )}
            {draftPoints.length >= 3 && (
              <polygon
                points={draftPoints.map((p) => `${p.x},${p.y}`).join(" ")}
                fill="rgba(186,239,204,0.24)"
                stroke="#176B45"
                strokeWidth="2.5"
              />
            )}
            {draftPoints.length === 2 && (
              <line
                x1={draftPoints[0].x} y1={draftPoints[0].y}
                x2={draftPoints[1].x} y2={draftPoints[1].y}
                stroke="#176B45" strokeWidth="2.5"
              />
            )}
            {draftPoints.map((p, i) => (
              <g key={p.index}>
                {tool === "remove" && <circle cx={p.x} cy={p.y} r="18" fill="transparent" />}
                <circle
                  cx={p.x} cy={p.y} r={i === 0 ? 8 : 6}
                  fill={i === 0 ? "#176B45" : "#FEFCF6"}
                  stroke="#176B45" strokeWidth="2.5"
                />
                <text x={p.x + 10} y={p.y - 8} fill="#123B2A" fontSize="11" fontWeight="700"
                  stroke="#FEFCF6" strokeWidth="3" paintOrder="stroke">{i + 1}</text>
              </g>
            ))}
            {gpsFix && (() => {
              const [x, y] = toScreen(gpsFix);
              return <g>
                <circle cx={x} cy={y} r="10" fill="rgba(23,107,69,0.22)" stroke="#176B45" strokeWidth="2" />
                <circle cx={x} cy={y} r="3.5" fill="#176B45" />
              </g>;
            })()}
          </svg>
        </div>
        <div className="satellite-zoom">
          <button type="button" aria-label="Zoom in" onClick={() => setZoom((z) => clampZoom(z + 1))}>+</button>
          <button type="button" aria-label="Zoom out" onClick={() => setZoom((z) => clampZoom(z - 1))}>−</button>
        </div>
        <div className="satellite-hint">
          {tool === "draw"
            ? "Click or tap to add boundary corners (minimum 4) · Drag to pan"
            : tool === "remove"
              ? "Tap a numbered vertex to remove it"
              : "Drag to pan · Use scroll or +/− to zoom"}
          {cursorGeo && ` · ${cursorGeo.latitude.toFixed(5)}, ${cursorGeo.longitude.toFixed(5)}`}
        </div>
        <div className="satellite-attribution">{attribution}</div>
      </div>

      <div className="form-inline" style={{ marginTop: 0 }}>
        <label className="field" style={{ flex: 1 }}>
          <span>Jump to surveyed coordinates</span>
          <div className="form-row">
            <input type="number" step="any" placeholder="Latitude" aria-label="Jump latitude"
              value={jumpLat} onChange={(e) => setJumpLat(e.target.value)} />
            <input type="number" step="any" placeholder="Longitude" aria-label="Jump longitude"
              value={jumpLon} onChange={(e) => setJumpLon(e.target.value)} />
          </div>
        </label>
        <button type="button" className="btn outline small" onClick={jumpToCoords}>Go to coordinates</button>
      </div>
      {jumpError && <p className="error-banner small" role="alert">{jumpError}</p>}
      {gpsMessage && <p className="muted small" role="status">{gpsMessage}</p>}
      {tileError && (
        <p className="muted small" role="status">
          Satellite tiles could not be loaded from the tile provider. The coordinate grid, drawing tools and coordinate table remain fully usable.
        </p>
      )}
      <div className="map-metrics">
        <span>Vertices: <b>{validPoints.length}</b> / minimum 4</span>
        <span>Computed area: <b>{area !== null ? fmtVal(area / 4046.86, "acres") : "—"}</b></span>
        {area !== null && <span className="muted">{fmtVal(area, "m²")}</span>}
      </div>
    </div>
  );
}
