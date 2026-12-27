/**
 * FarmTwin M11 — Geographical 2D Farm Twin Renderer (SVG + Equirectangular GIS).
 *
 * Uses actual M07 lat/lon coordinates with cos(mean_lat) meter scaling.
 * Never invents hardcoded coordinates, imagery, or artificial robot motion.
 */
(function () {
  const SVG_NS = "http://www.w3.org/2000/svg";

  function svgEl(tag, attrs = {}) {
    const node = document.createElementNS(SVG_NS, tag);
    Object.entries(attrs).forEach(([k, v]) => {
      if (v !== null && v !== undefined) node.setAttribute(k, String(v));
    });
    return node;
  }

  function freshnessColor(freshness) {
    if (freshness === "fresh" || freshness === "online") return "#2ea043";
    if (freshness === "stale") return "#f0883e";
    if (freshness === "fault") return "#f85149";
    return "#8b949e";
  }

  class FarmGeoMap {
    constructor(container, callbacks = {}) {
      this.container = container;
      this.onSelect = callbacks.onSelect || (() => {});
      this.state = null;
      this.history = [];
      this.selected = null; // { kind, id }
      this.layers = { zones: true, sensors: true, robots: true, history: true };
      this.zoom = 1;
      this.panX = 0;
      this.panY = 0;
      this._dragging = false;
      this._dragStart = null;

      this.svg = svgEl("svg", { class: "twin-map-svg", role: "img", "aria-label": "Geographical Farm Map" });
      this.container.innerHTML = "";
      this.container.appendChild(this.svg);
      this._bindInteractions();
    }

    _bindInteractions() {
      this.svg.addEventListener("wheel", (e) => {
        e.preventDefault();
        const factor = e.deltaY < 0 ? 1.15 : 0.87;
        this.zoom = Math.max(0.4, Math.min(12, this.zoom * factor));
        this.render();
      }, { passive: false });

      this.svg.addEventListener("pointerdown", (e) => {
        if (e.target.closest("[data-selectable]")) return;
        this._dragging = true;
        this._dragMoved = false;
        this._dragStart = { x: e.clientX, y: e.clientY, px: this.panX, py: this.panY };
        this.svg.setPointerCapture(e.pointerId);
      });

      this.svg.addEventListener("pointermove", (e) => {
        if (!this._dragging || !this._dragStart) return;
        const dx = e.clientX - this._dragStart.x;
        const dy = e.clientY - this._dragStart.y;
        if (Math.abs(dx) > 3 || Math.abs(dy) > 3) this._dragMoved = true;
        this.panX = this._dragStart.px + dx;
        this.panY = this._dragStart.py + dy;
        this.render();
      });

      const endDrag = () => { this._dragging = false; this._dragStart = null; };
      this.svg.addEventListener("pointerup", endDrag);
      this.svg.addEventListener("pointercancel", endDrag);
    }

    setData(state, history = null) {
      this.state = state;
      if (history !== null) this.history = history;
      this.render();
    }

    setLayers(layers) {
      this.layers = Object.assign({}, this.layers, layers);
      this.render();
    }

    setSelected(selected) {
      this.selected = selected;
      this.render();
    }

    zoomBy(factor) {
      this.zoom = Math.max(0.4, Math.min(12, this.zoom * factor));
      this.render();
    }

    resetView() {
      this.zoom = 1;
      this.panX = 0;
      this.panY = 0;
      this.render();
    }

    _computeProjection(width, height) {
      const boundary = (this.state && this.state.farm && this.state.farm.boundary) || [];
      if (boundary.length < 3) return null;

      const allPts = boundary.slice();
      if (this.state.robots) {
        this.state.robots.forEach((r) => {
          if (r.gps && r.gps.location_available && r.gps.latitude !== null && r.gps.longitude !== null) {
            allPts.push({ latitude: r.gps.latitude, longitude: r.gps.longitude });
          }
        });
      }
      if (this.state.sensors) {
        this.state.sensors.forEach((s) => {
          if (s.position_available && s.latitude !== null && s.longitude !== null) {
            allPts.push({ latitude: s.latitude, longitude: s.longitude });
          }
        });
      }
      if (this.layers.history && this.history.length) {
        this.history.forEach((pt) => allPts.push({ latitude: pt.latitude, longitude: pt.longitude }));
      }

      const meanLat = allPts.reduce((a, p) => a + p.latitude, 0) / allPts.length;
      const kx = 111139.0 * Math.cos((meanLat * Math.PI) / 180);
      const ky = 111139.0;
      const refLat = meanLat;
      const refLon = allPts.reduce((a, p) => a + p.longitude, 0) / allPts.length;

      const toMeters = (lat, lon) => ({ x: (lon - refLon) * kx, y: (lat - refLat) * ky });
      const metersPts = allPts.map((p) => toMeters(p.latitude, p.longitude));
      let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
      metersPts.forEach((m) => {
        if (m.x < minX) minX = m.x;
        if (m.x > maxX) maxX = m.x;
        if (m.y < minY) minY = m.y;
        if (m.y > maxY) maxY = m.y;
      });
      const spanX = Math.max(10, maxX - minX);
      const spanY = Math.max(10, maxY - minY);
      const pad = 44;
      const baseScale = Math.min((width - pad * 2) / spanX, (height - pad * 2) / spanY);
      const scale = baseScale * this.zoom;
      const cx = (minX + maxX) / 2;
      const cy = (minY + maxY) / 2;

      return {
        scale,
        toMeters,
        toScreen(lat, lon) {
          const m = toMeters(lat, lon);
          return {
            x: width / 2 + (m.x - cx) * scale + this.panX,
            y: height / 2 - (m.y - cy) * scale + this.panY,
          };
        },
        meanLat,
        spanMeters: Math.max(spanX, spanY),
      };
    }

    render() {
      const rect = this.container.getBoundingClientRect();
      const width = Math.max(300, Math.floor(rect.width || 560));
      const height = Math.max(260, Math.floor(rect.height || 380));
      this.svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
      this.svg.innerHTML = "";

      const proj = this._computeProjection(width, height);
      if (!proj) {
        const msg = svgEl("text", {
          x: width / 2,
          y: height / 2,
          "text-anchor": "middle",
          fill: "#8b949e",
          "font-size": 14,
        });
        msg.textContent = "No farm boundary registered in M07.";
        this.svg.appendChild(msg);
        return;
      }

      // Subtle background coordinate grid
      const gridGroup = svgEl("g", { opacity: "0.22" });
      for (let x = 0; x < width; x += 60) {
        gridGroup.appendChild(svgEl("line", { x1: x, y1: 0, x2: x, y2: height, stroke: "#30363d", "stroke-width": 1 }));
      }
      for (let y = 0; y < height; y += 60) {
        gridGroup.appendChild(svgEl("line", { x1: 0, y1: y, x2: width, y2: y, stroke: "#30363d", "stroke-width": 1 }));
      }
      this.svg.appendChild(gridGroup);

      // Farm boundary polygon
      const boundaryPts = this.state.farm.boundary
        .map((p) => proj.toScreen(p.latitude, p.longitude))
        .map((pt) => `${pt.x.toFixed(1)},${pt.y.toFixed(1)}`)
        .join(" ");
      const farmPoly = svgEl("polygon", {
        points: boundaryPts,
        fill: "rgba(46, 160, 67, 0.14)",
        stroke: this.state.farm.status === "verified" ? "#3fb950" : "#58a6ff",
        "stroke-width": 2.5,
      });
      farmPoly.addEventListener("click", () => {
        if (this._dragMoved) return;
        this.onSelect({ kind: "farm", id: this.state.farm.farm_boundary_id, data: this.state.farm });
      });
      this.svg.appendChild(farmPoly);

      // Zones
      if (this.layers.zones && this.state.zones) {
        this.state.zones.forEach((zone) => {
          if (!zone.boundary || zone.boundary.length < 3) return;
          const isSel = this.selected && this.selected.kind === "zone" && this.selected.id === zone.zone_id;
          const screenPts = zone.boundary.map((p) => proj.toScreen(p.latitude, p.longitude));
          const ptsStr = screenPts.map((pt) => `${pt.x.toFixed(1)},${pt.y.toFixed(1)}`).join(" ");
          const g = svgEl("g", { "data-selectable": "zone", class: "map-clickable" });
          g.appendChild(
            svgEl("polygon", {
              points: ptsStr,
              fill: zone.status === "active"
                ? (isSel ? "rgba(240,136,62,0.34)" : "rgba(56,139,253,0.18)")
                : "rgba(139,148,158,0.15)",
              stroke: isSel ? "#f0883e" : (zone.status === "active" ? "#58a6ff" : "#8b949e"),
              "stroke-width": isSel ? 2.8 : 1.5,
              "stroke-dasharray": zone.status === "active" ? "" : "4 3",
            })
          );
          const cx = screenPts.reduce((a, p) => a + p.x, 0) / screenPts.length;
          const cy = screenPts.reduce((a, p) => a + p.y, 0) / screenPts.length;
          const label = svgEl("text", {
            x: cx,
            y: cy,
            "text-anchor": "middle",
            fill: "#e6edf3",
            "font-size": 11,
            "font-weight": 600,
          });
          label.textContent = zone.crop ? `${zone.name} (${zone.crop})` : zone.name;
          g.appendChild(label);
          g.addEventListener("click", () => this.onSelect({ kind: "zone", id: zone.zone_id, data: zone }));
          this.svg.appendChild(g);
        });
      }

      // Historical GPS path polyline (only real M07 records)
      if (this.layers.history && this.history.length > 1) {
        const byRobot = {};
        this.history.forEach((pt) => {
          (byRobot[pt.robot_uid] = byRobot[pt.robot_uid] || []).push(pt);
        });
        Object.values(byRobot).forEach((pts) => {
          pts.sort((a, b) => new Date(a.device_timestamp) - new Date(b.device_timestamp));
          const d = pts
            .map((p) => proj.toScreen(p.latitude, p.longitude))
            .map((s, idx) => `${idx === 0 ? "M" : "L"}${s.x.toFixed(1)},${s.y.toFixed(1)}`)
            .join(" ");
          this.svg.appendChild(
            svgEl("path", {
              d,
              fill: "none",
              stroke: "#a371f7",
              "stroke-width": 2,
              "stroke-dasharray": "5 3",
              opacity: "0.85",
            })
          );
        });
      }

      // Registered positioned sensors ONLY (never invent positions)
      if (this.layers.sensors && this.state.sensors) {
        this.state.sensors.forEach((sensor) => {
          if (!sensor.position_available || sensor.latitude === null || sensor.longitude === null) return;
          const pt = proj.toScreen(sensor.latitude, sensor.longitude);
          const isSel = this.selected && this.selected.kind === "sensor" && this.selected.id === sensor.device_id;
          const color = freshnessColor(sensor.freshness);
          const g = svgEl("g", { "data-selectable": "sensor", class: "map-clickable" });
          if (isSel) {
            g.appendChild(svgEl("circle", { cx: pt.x, cy: pt.y, r: 12, fill: "none", stroke: "#f0883e", "stroke-width": 2 }));
          }
          g.appendChild(svgEl("rect", { x: pt.x - 6, y: pt.y - 6, width: 12, height: 12, rx: 3, fill: color, stroke: "#0d1117", "stroke-width": 1.5 }));
          const lbl = svgEl("text", { x: pt.x + 10, y: pt.y + 4, fill: "#e6edf3", "font-size": 10 });
          lbl.textContent = sensor.device_name || sensor.device_id;
          g.appendChild(lbl);
          g.addEventListener("click", () => this.onSelect({ kind: "sensor", id: sensor.device_id, data: sensor }));
          this.svg.appendChild(g);
        });
      }

      // Robots with real GPS coordinates
      if (this.layers.robots && this.state.robots) {
        this.state.robots.forEach((robot) => {
          const gps = robot.gps;
          if (!gps || !gps.location_available || gps.latitude === null || gps.longitude === null) return;
          const pt = proj.toScreen(gps.latitude, gps.longitude);
          const isSel = this.selected && this.selected.kind === "robot" && this.selected.id === robot.robot_uid;
          const color = freshnessColor(robot.connection_status === "fault" ? "fault" : gps.freshness);
          const g = svgEl("g", { "data-selectable": "robot", class: "map-clickable" });
          if (gps.accuracy_meters && gps.accuracy_meters > 0) {
            const rPx = Math.max(8, Math.min(80, gps.accuracy_meters * proj.scale));
            g.appendChild(svgEl("circle", { cx: pt.x, cy: pt.y, r: rPx, fill: "rgba(88,166,255,0.12)", stroke: "#58a6ff", "stroke-width": 1, "stroke-dasharray": "3 3" }));
          }
          if (isSel) {
            g.appendChild(svgEl("circle", { cx: pt.x, cy: pt.y, r: 15, fill: "none", stroke: "#f0883e", "stroke-width": 2.5 }));
          }
          g.appendChild(svgEl("circle", { cx: pt.x, cy: pt.y, r: 9, fill: color, stroke: "#fff", "stroke-width": 2 }));
          const lbl = svgEl("text", { x: pt.x, y: pt.y - 13, "text-anchor": "middle", fill: "#fff", "font-size": 11, "font-weight": 700 });
          lbl.textContent = robot.name || robot.robot_uid;
          g.appendChild(lbl);
          g.addEventListener("click", () => this.onSelect({ kind: "robot", id: robot.robot_uid, data: robot }));
          this.svg.appendChild(g);
        });
      }

      // Scale bar (meters) & North arrow
      const targetBarPx = 90;
      const rawMeters = targetBarPx / proj.scale;
      const niceSteps = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000];
      const barMeters = niceSteps.find((s) => s >= rawMeters * 0.6) || niceSteps[niceSteps.length - 1];
      const barPx = barMeters * proj.scale;
      const bx = 16, by = height - 18;
      this.svg.appendChild(svgEl("line", { x1: bx, y1: by, x2: bx + barPx, y2: by, stroke: "#e6edf3", "stroke-width": 2.5 }));
      const scaleLbl = svgEl("text", { x: bx, y: by - 6, fill: "#e6edf3", "font-size": 10 });
      scaleLbl.textContent = barMeters >= 1000 ? `${(barMeters / 1000).toFixed(1)} km` : `${barMeters} m`;
      this.svg.appendChild(scaleLbl);

      const nx = width - 26, ny = 28;
      const northLbl = svgEl("text", { x: nx, y: ny, "text-anchor": "middle", fill: "#e6edf3", "font-size": 12, "font-weight": 700 });
      northLbl.textContent = "N ↑";
      this.svg.appendChild(northLbl);
    }
  }

  window.FarmGeoMap = FarmGeoMap;
})();
