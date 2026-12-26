/**
 * FarmTwin M11 — Interactive 3D Digital Twin Renderer (Self-Contained HTML5 Canvas 3D).
 *
 * Zero external CDN dependencies (strict CSP & offline friendly).
 * Supports drag-rotate, shift/right-drag pan, scroll-zoom, reset camera,
 * depth-sorted Lambert-shaded primitives, and click picking for:
 *   - Real M07 farm boundary & zones (projected in meters via cos(mean_lat))
 *   - 4-wheel FarmTwin robot (chassis, 4 DC geared wheels, spray tank,
 *     pump/nozzles, solar panel, ESP32 controller, GPS mast)
 *   - Registered soil/environmental sensors ONLY (never invents coordinates)
 */
(function () {
  function statusColor(status, fallback) {
    if (status === "online" || status === "fresh" || status === "available") return "#2ea043";
    if (status === "stale") return "#f0883e";
    if (status === "fault") return "#f85149";
    if (status === "not_integrated") return "#6e7681";
    return fallback || "#8b949e";
  }

  function shadeHex(hex, factor) {
    const clean = hex.replace("#", "");
    const r = Math.max(0, Math.min(255, Math.round(parseInt(clean.slice(0, 2), 16) * factor)));
    const g = Math.max(0, Math.min(255, Math.round(parseInt(clean.slice(2, 4), 16) * factor)));
    const b = Math.max(0, Math.min(255, Math.round(parseInt(clean.slice(4, 6), 16) * factor)));
    return `rgb(${r},${g},${b})`;
  }

  class FarmTwin3D {
    constructor(container, callbacks = {}) {
      this.container = container;
      this.onSelect = callbacks.onSelect || (() => {});
      this.canvas = document.createElement("canvas");
      this.canvas.className = "twin-3d-canvas";
      this.ctx = this.canvas.getContext("2d");
      this.container.innerHTML = "";
      this.container.appendChild(this.canvas);

      this.state = null;
      this.selected = null;
      this.layers = { zones: true, sensors: true, robots: true };
      this.yaw = -0.68;
      this.pitch = 0.56;
      this.distance = 42;
      this.targetX = 0;
      this.targetZ = 0;
      this._pickFaces = [];
      this._drag = null;

      this._bindInteractions();
      window.addEventListener("resize", () => this.render());
    }

    _bindInteractions() {
      this.canvas.addEventListener("contextmenu", (e) => e.preventDefault());
      this.canvas.addEventListener("pointerdown", (e) => {
        this._drag = {
          x: e.clientX,
          y: e.clientY,
          yaw: this.yaw,
          pitch: this.pitch,
          tx: this.targetX,
          tz: this.targetZ,
          pan: e.button === 2 || e.shiftKey,
          moved: false,
        };
        this.canvas.setPointerCapture(e.pointerId);
      });

      this.canvas.addEventListener("pointermove", (e) => {
        if (!this._drag) return;
        const dx = e.clientX - this._drag.x;
        const dy = e.clientY - this._drag.y;
        if (Math.abs(dx) + Math.abs(dy) > 4) this._drag.moved = true;
        if (this._drag.pan) {
          const panScale = this.distance * 0.0025;
          this.targetX = this._drag.tx - dx * panScale * Math.cos(this.yaw) - dy * panScale * Math.sin(this.yaw);
          this.targetZ = this._drag.tz + dx * panScale * Math.sin(this.yaw) - dy * panScale * Math.cos(this.yaw);
        } else {
          this.yaw = this._drag.yaw - dx * 0.008;
          this.pitch = Math.max(0.18, Math.min(1.42, this._drag.pitch + dy * 0.008));
        }
        this.render();
      });

      this.canvas.addEventListener("pointerup", (e) => {
        const wasClick = this._drag && !this._drag.moved;
        this._drag = null;
        if (wasClick) this._handlePick(e);
      });

      this.canvas.addEventListener("wheel", (e) => {
        e.preventDefault();
        const factor = e.deltaY < 0 ? 0.88 : 1.13;
        this.distance = Math.max(6, Math.min(260, this.distance * factor));
        this.render();
      }, { passive: false });
    }

    setData(state) {
      const previousFarm = this.state && this.state.farm ? this.state.farm.farm_id : null;
      this.state = state;
      const nextFarm = state && state.farm ? state.farm.farm_id : null;
      if (nextFarm !== previousFarm) this._fitToFarm();
      this.render();
    }

    _fitToFarm() {
      const geo = this._makeGeoOrigin();
      const boundary = (this.state && this.state.farm && this.state.farm.boundary) || [];
      if (!geo || boundary.length < 3) return;
      const m = boundary.map((p) => geo.toXZ(p.latitude, p.longitude));
      const span = Math.max(
        Math.max(...m.map((p) => Math.abs(p.x))) * 2,
        Math.max(...m.map((p) => Math.abs(p.z))) * 2
      );
      this.targetX = 0;
      this.targetZ = 0;
      this.distance = Math.max(10, Math.min(260, span * 0.8));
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
      this.distance = Math.max(6, Math.min(260, this.distance * factor));
      this.render();
    }

    resetCamera() {
      this.yaw = -0.68;
      this.pitch = 0.56;
      this.targetX = 0;
      this.targetZ = 0;
      this.distance = 42;
      this.render();
    }

    _pointInPoly2D(px, py, pts) {
      let inside = false;
      for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
        const xi = pts[i].x, yi = pts[i].y;
        const xj = pts[j].x, yj = pts[j].y;
        const intersect = ((yi > py) !== (yj > py)) && (px < ((xj - xi) * (py - yi)) / (yj - yi) + xi);
        if (intersect) inside = !inside;
      }
      return inside;
    }

    _handlePick(e) {
      const rect = this.canvas.getBoundingClientRect();
      const mx = e.clientX - rect.left;
      const my = e.clientY - rect.top;
      for (let i = this._pickFaces.length - 1; i >= 0; i--) {
        const f = this._pickFaces[i];
        if (f.pick && this._pointInPoly2D(mx, my, f.pts)) {
          this.onSelect(f.pick);
          return;
        }
      }
    }

    _makeGeoOrigin() {
      const boundary = (this.state && this.state.farm && this.state.farm.boundary) || [];
      if (boundary.length < 3) return null;
      const meanLat = boundary.reduce((a, p) => a + p.latitude, 0) / boundary.length;
      const meanLon = boundary.reduce((a, p) => a + p.longitude, 0) / boundary.length;
      const kx = 111139.0 * Math.cos((meanLat * Math.PI) / 180);
      const ky = 111139.0;
      return {
        toXZ(lat, lon) {
          return { x: (lon - meanLon) * kx, z: -(lat - meanLat) * ky };
        },
      };
    }

    _project(x, y, z, width, height) {
      const dx = x - this.targetX;
      const dy = y;
      const dz = z - this.targetZ;

      const cosY = Math.cos(this.yaw), sinY = Math.sin(this.yaw);
      const rx = dx * cosY - dz * sinY;
      const rz = dx * sinY + dz * cosY;

      const cosP = Math.cos(this.pitch), sinP = Math.sin(this.pitch);
      const ry = dy * cosP - rz * sinP;
      const rz2 = dy * sinP + rz * cosP + this.distance;
      if (rz2 <= 0.5) return null;

      const fov = Math.min(width, height) * 0.95;
      return {
        x: width / 2 + (rx / rz2) * fov,
        y: height / 2 - (ry / rz2) * fov,
        depth: rz2,
      };
    }

    _pushBox(faces, cx, cy, cz, sx, sy, sz, color, pick, width, height, stroke) {
      const hx = sx / 2, hy = sy / 2, hz = sz / 2;
      const v = [
        [cx - hx, cy - hy, cz - hz], [cx + hx, cy - hy, cz - hz],
        [cx + hx, cy + hy, cz - hz], [cx - hx, cy + hy, cz - hz],
        [cx - hx, cy - hy, cz + hz], [cx + hx, cy - hy, cz + hz],
        [cx + hx, cy + hy, cz + hz], [cx - hx, cy + hy, cz + hz],
      ];
      const defs = [
        { idx: [3, 2, 6, 7], shade: 1.15 }, // top
        { idx: [4, 5, 6, 7], shade: 0.95 }, // front
        { idx: [1, 0, 3, 2], shade: 0.78 }, // back
        { idx: [0, 4, 7, 3], shade: 0.85 }, // left
        { idx: [5, 1, 2, 6], shade: 0.88 }, // right
      ];
      defs.forEach((d) => {
        const pts = d.idx.map((i) => this._project(v[i][0], v[i][1], v[i][2], width, height));
        if (pts.some((p) => p === null)) return;
        const depth = pts.reduce((a, p) => a + p.depth, 0) / pts.length;
        faces.push({ pts, depth, fill: shadeHex(color, d.shade), stroke: stroke || "rgba(13,17,23,0.55)", pick });
      });
    }

    _pushRobot(faces, rx, rz, robot, width, height) {
      // Visual scale so the 4-wheel robot is clearly inspectable at farm zoom.
      const s = 1.6;
      const isSelRobot = this.selected && this.selected.kind === "robot" && this.selected.id === robot.robot_uid;
      const selStroke = isSelRobot ? "#f0883e" : "rgba(13,17,23,0.65)";
      const pickComp = (compId, compName, mod, status, details) => ({
        kind: "component",
        id: `${robot.robot_uid}:${compId}`,
        data: { robot_uid: robot.robot_uid, robot_name: robot.name, component_id: compId, name: compName, source_module: mod, status, details, robot },
      });

      // 4x DC Geared Motor Wheels
      const wheelOffsets = [[-0.95, -0.75], [0.95, -0.75], [-0.95, 0.75], [0.95, 0.75]];
      wheelOffsets.forEach(([ox, oz]) => {
        this._pushBox(
          faces, rx + ox * s, 0.35 * s, rz + oz * s, 0.45 * s, 0.65 * s, 0.32 * s,
          "#2d333b",
          pickComp("drive_motors", "4x DC Geared Motors", "M06", robot.connection_status, "Controlled strictly via authorized M06 movement workflow."),
          width, height, selStroke
        );
      });

      // Chassis body
      this._pushBox(
        faces, rx, 0.65 * s, rz, 2.0 * s, 0.42 * s, 1.35 * s,
        "#388bfd",
        pickComp("chassis", "4-Wheel Chassis", "M06", robot.connection_status, `Movement state: ${robot.movement_state}`),
        width, height, selStroke
      );

      // Spray Tank (M09 pending)
      this._pushBox(
        faces, rx - 0.35 * s, 1.25 * s, rz, 1.0 * s, 0.85 * s, 0.95 * s,
        "#58a6ff",
        pickComp("spray_tank", "Spray Tank", "M09", "not_integrated", "Tank level telemetry pending M09 integration."),
        width, height, "#1f6feb"
      );

      // Pump & Spray Boom with Nozzles (M08 pending)
      this._pushBox(
        faces, rx - 1.15 * s, 0.95 * s, rz, 0.22 * s, 0.16 * s, 2.1 * s,
        "#6e7681",
        pickComp("pump_nozzles", "Pump & Spray Nozzles", "M08", "not_integrated", "Irrigation pump status pending M08 integration."),
        width, height
      );

      // Solar Panel & Battery (M10 pending)
      this._pushBox(
        faces, rx + 0.35 * s, 1.55 * s, rz, 0.95 * s, 0.1 * s, 1.15 * s,
        "#1f6f3a",
        pickComp("power_system", "Battery & Solar Panel", "M10", "not_integrated", "Battery % and solar charging pending M10 integration."),
        width, height, "#2ea043"
      );

      // ESP32 Controller Box
      this._pushBox(
        faces, rx + 0.62 * s, 1.05 * s, rz, 0.55 * s, 0.32 * s, 0.55 * s,
        statusColor(robot.connection_status, "#8b949e"),
        pickComp("esp32_controller", "ESP32 Controller", "M02", robot.connection_status, `Device: ${robot.device_id || "unassociated"} | Online: ${robot.online ? "yes" : "no"}`),
        width, height
      );

      // GPS Mast
      this._pushBox(
        faces, rx + 0.72 * s, 1.85 * s, rz - 0.35 * s, 0.12 * s, 0.6 * s, 0.12 * s,
        statusColor(robot.gps ? robot.gps.freshness : "no_data"),
        pickComp("gps_module", "GPS Module", "M07", robot.gps ? robot.gps.freshness : "no_data", robot.gps && robot.gps.location_available ? `${robot.gps.latitude.toFixed(6)}, ${robot.gps.longitude.toFixed(6)}` : "No GPS fix received yet."),
        width, height
      );
    }

    render() {
      const rect = this.container.getBoundingClientRect();
      const width = Math.max(300, Math.floor(rect.width || 560));
      const height = Math.max(260, Math.floor(rect.height || 380));
      const dpr = window.devicePixelRatio || 1;
      this.canvas.width = width * dpr;
      this.canvas.height = height * dpr;
      this.canvas.style.width = `${width}px`;
      this.canvas.style.height = `${height}px`;
      const ctx = this.ctx;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      // Sky-to-ground subtle dark gradient
      const bg = ctx.createLinearGradient(0, 0, 0, height);
      bg.addColorStop(0, "#0b1220");
      bg.addColorStop(1, "#0d1117");
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, width, height);

      const faces = [];
      const geo = this._makeGeoOrigin();

      // Ground reference grid
      ctx.strokeStyle = "rgba(48,54,61,0.4)";
      ctx.lineWidth = 1;
      for (let g = -40; g <= 40; g += 10) {
        const a = this._project(g, 0, -40, width, height);
        const b = this._project(g, 0, 40, width, height);
        const c = this._project(-40, 0, g, width, height);
        const d = this._project(40, 0, g, width, height);
        if (a && b) { ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke(); }
        if (c && d) { ctx.beginPath(); ctx.moveTo(c.x, c.y); ctx.lineTo(d.x, d.y); ctx.stroke(); }
      }

      if (geo && this.state && this.state.farm) {
        // Farm terrain polygon (scaled relative to real meters, clamped for comfort)
        const farmPts = this.state.farm.boundary
          .map((p) => geo.toXZ(p.latitude, p.longitude))
          .map((m) => this._project(m.x, 0, m.z, width, height));
        if (!farmPts.some((p) => p === null)) {
          faces.push({
            pts: farmPts,
            depth: 9999,
            fill: "rgba(35, 110, 52, 0.42)",
            stroke: this.state.farm.status === "verified" ? "#3fb950" : "#58a6ff",
            pick: { kind: "farm", id: this.state.farm.farm_id, data: this.state.farm },
          });
        }

        // Zones
        if (this.layers.zones && this.state.zones) {
          this.state.zones.forEach((z) => {
            if (!z.boundary || z.boundary.length < 3) return;
            const zPts = z.boundary
              .map((p) => geo.toXZ(p.latitude, p.longitude))
              .map((m) => this._project(m.x, 0.12, m.z, width, height));
            if (zPts.some((p) => p === null)) return;
            const isSel = this.selected && this.selected.kind === "zone" && this.selected.id === z.zone_id;
            faces.push({
              pts: zPts,
              depth: 9990,
              fill: isSel ? "rgba(240,136,62,0.45)" : "rgba(56,139,253,0.28)",
              stroke: isSel ? "#f0883e" : "#58a6ff",
              pick: { kind: "zone", id: z.zone_id, data: z },
            });
          });
        }

        // Positioned sensors ONLY
        if (this.layers.sensors && this.state.sensors) {
          this.state.sensors.forEach((sensor) => {
            if (!sensor.position_available || sensor.latitude === null || sensor.longitude === null) return;
            const m = geo.toXZ(sensor.latitude, sensor.longitude);
            const isSel = this.selected && this.selected.kind === "sensor" && this.selected.id === sensor.device_id;
            const color = statusColor(sensor.freshness);
            const pick = { kind: "sensor", id: sensor.device_id, data: sensor };
            this._pushBox(faces, m.x, 1.0, m.z, 0.3, 2.0, 0.3, "#8b949e", pick, width, height);
            this._pushBox(faces, m.x, 2.25, m.z, 0.85, 0.55, 0.85, color, pick, width, height, isSel ? "#f0883e" : "#fff");
          });
        }
      }

      // Robots: placed at REAL GPS coordinates when available; otherwise shown at origin
      // with an honest "Awaiting GPS Fix" label (never fabricates movement).
      let awaitingGps = false;
      if (this.layers.robots && this.state && this.state.robots) {
        this.state.robots.forEach((robot, idx) => {
          let rx = idx * 6;
          let rz = 0;
          if (geo && robot.gps && robot.gps.location_available && robot.gps.latitude !== null && robot.gps.longitude !== null) {
            const m = geo.toXZ(robot.gps.latitude, robot.gps.longitude);
            rx = m.x;
            rz = m.z;
          } else {
            awaitingGps = true;
          }
          this._pushRobot(faces, rx, rz, robot, width, height);
        });
      }

      // Painter's algorithm sort (far → near)
      faces.sort((a, b) => b.depth - a.depth);
      this._pickFaces = faces;
      faces.forEach((f) => {
        ctx.beginPath();
        f.pts.forEach((p, idx) => (idx === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
        ctx.closePath();
        ctx.fillStyle = f.fill;
        ctx.fill();
        ctx.strokeStyle = f.stroke;
        ctx.lineWidth = 1.1;
        ctx.stroke();
      });

      // Overlay hints (honest state notices)
      ctx.fillStyle = "rgba(230,237,243,0.75)";
      ctx.font = "11px system-ui, sans-serif";
      ctx.fillText("Drag: Rotate · Shift/Right-Drag: Pan · Scroll: Zoom · Click component to inspect", 12, height - 12);
      if (!geo) {
        ctx.fillStyle = "#f0883e";
        ctx.fillText("No farm boundary registered in M07 — showing robot model at reference origin only.", 12, 22);
      } else if (awaitingGps) {
        ctx.fillStyle = "#f0883e";
        ctx.fillText(
          "GPS unavailable — one or more robots are drawn at the farm reference point, NOT at their real position.",
          12,
          22
        );
      }
    }
  }

  window.FarmTwin3D = FarmTwin3D;
})();
