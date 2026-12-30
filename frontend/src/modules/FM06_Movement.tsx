import { useState } from "react";
import { api } from "../api";
import type { GenericRecord } from "../types";
import { asArray, newMessageId } from "../utils";
import { ModuleShell } from "../components/ModuleShell";
import { useModuleData } from "../components/hooks";
import { DeviceAuthFields, useDeviceAuth } from "../components/DeviceAuthPicker";
import { Badge, Card, EmptyState, JsonTable, SelectField, TextField } from "../components/ui";

export function FM06_Movement() {
  const m = useModuleData({
    robots: () => api.robots(100),
  });
  const dauth = useDeviceAuth();
  const [action, setAction] = useState("forward");
  const [speed, setSpeed] = useState("30");
  const [duration, setDuration] = useState("5");
  const [requestId, setRequestId] = useState(newMessageId());
  const [control, setControl] = useState<GenericRecord | null>(null);
  const [controlError, setControlError] = useState("");
  const [robotUid, setRobotUid] = useState("");
  const [commands, setCommands] = useState<GenericRecord[]>([]);
  const [opStatus, setOpStatus] = useState("maintenance");
  const [pw, setPw] = useState("");

  const robots = asArray(m.data.robots as { items?: GenericRecord[] });

  async function inspectControl(id: string) {
    dauth.choose(id);
    setControlError("");
    try { setControl(await api.controlState(id)); }
    catch (err) { setControlError(err instanceof Error ? err.message : "Control state unavailable"); setControl(null); }
  }

  async function loadCommands(uid: string) {
    setRobotUid(uid);
    if (!uid) return;
    try { setCommands(asArray(await api.robotMovementCommands(uid, 50))); }
    catch (err) { m.showError(err); }
  }

  return (
    <ModuleShell code="FM06" title="Robot Movement and Control"
      description="M06 movement commands, safety stop and emergency stop with explicit device credentials."
      loading={m.loading} success={m.notice} errors={m.errors} onRefresh={() => void m.refresh()}>
      <div className="ops-grid">
        <div className="detail-stack">
          <Card title="Send movement command" subtitle="Device-authenticated (X-Device-Id / X-Device-Secret)">
            <div className="form-stack">
              <DeviceAuthFields {...dauth} />
              <div className="form-row">
                <SelectField label="Action" value={action} onChange={setAction}
                  options={["forward", "backward", "left", "right"].map((v) => ({ value: v, label: v }))} />
                <TextField label="Speed (%)" type="number" min={1} max={100} value={speed} onChange={setSpeed} required />
                <TextField label="Duration (s)" type="number" min={1} value={duration} onChange={setDuration} required />
              </div>
              <TextField label="request_id" value={requestId} onChange={setRequestId} required hint="8–64 chars: A-Z a-z 0-9 _ . : -" />
              <button type="button" className="btn primary" disabled={!dauth.auth()} onClick={async () => {
                const auth = dauth.auth();
                if (!auth) return;
                try {
                  await m.run(() => api.submitMovementCommand(auth.deviceId, auth.deviceSecret, {
                    action, speed_percent: Number(speed), duration_seconds: Number(duration), request_id: requestId,
                  }), "Movement command submitted.");
                  setRequestId(newMessageId());
                  void inspectControl(auth.deviceId);
                } catch (err) { m.showError(err); }
              }}>Send command</button>
            </div>
            <h4 className="subhead">Stop & emergency controls</h4>
            <div className="row-actions">
              <button type="button" className="btn ghost small" disabled={!dauth.auth()} onClick={async () => {
                const auth = dauth.auth(); if (!auth) return;
                try { await m.run(() => api.movementStop(auth.deviceId, auth.deviceSecret, {}), "Movement stop requested."); }
                catch (err) { m.showError(err); }
              }}>Stop movement</button>
              <button type="button" className="btn danger small" disabled={!dauth.deviceId} onClick={async () => {
                try { await m.run(() => api.emergencyStop(dauth.deviceId), "Emergency stop activated."); }
                catch (err) { m.showError(err); }
              }}>Emergency stop</button>
              <button type="button" className="btn ghost small" disabled={!dauth.deviceId} onClick={async () => {
                const pw = window.prompt("Current account password to reset emergency stop", "");
                if (pw === null) return;
                try { await m.run(() => api.emergencyStopReset(dauth.deviceId, pw), "Emergency stop reset."); }
                catch (err) { m.showError(err); }
              }}>Reset E-Stop</button>
            </div>
          </Card>

          <Card title="Device control state" subtitle={dauth.deviceId || "Select a device"}>
            <div className="row-actions" style={{ marginBottom: 10 }}>
              {dauth.devices.slice(0, 6).map((d) => (
                <button key={String(d.device_id)} type="button" className={`btn small ${dauth.deviceId === String(d.device_id) ? "primary" : "ghost"}`}
                  onClick={() => void inspectControl(String(d.device_id))}>{String(d.name ?? d.device_id)}</button>
              ))}
            </div>
            {controlError && <p className="small muted">{controlError}</p>}
            {control ? <JsonTable rows={[control]} /> : <EmptyState icon="🕹️" title="No control state" message="Select a device to inspect its live control state." />}
          </Card>
        </div>

        <div className="detail-stack">
          <Card title="Command history" subtitle="M06 robot movement command log">
            <SelectField label="Robot" value={robotUid} onChange={(v) => void loadCommands(v)}
              options={[{ value: "", label: "Select a robot…" }, ...robots.map((r) => ({ value: String(r.robot_uid), label: `${r.name} (${r.robot_uid})` }))]} />
            {commands.length === 0 ? <EmptyState icon="📜" title="No commands" message="Select a robot to view recorded movement commands." /> :
              <div className="entity-list">{commands.map((c, i) => (
                <div key={i} className="entity-row">
                  <div><b>{String(c.action ?? "Command")}</b> <Badge value={c.status ? String(c.status) : null} />
                    <div className="muted small">{String(c.command_id ?? "")} · {String(c.speed_percent ?? "")}% · {String(c.duration_seconds ?? "")}s · {String(c.created_at ?? "")}</div>
                  </div>
                </div>
              ))}</div>}
          </Card>
          <Card title="Robot operational status" subtitle="M02 status maintenance">
            <SelectField label="Robot" value={robotUid} onChange={(v) => void loadCommands(v)}
              options={[{ value: "", label: "Select a robot…" }, ...robots.map((r) => ({ value: String(r.robot_uid), label: `${r.name} (${r.robot_uid})` }))]} />
            <div className="form-row" style={{ marginTop: 10 }}>
              <SelectField label="Operational status" value={opStatus} onChange={setOpStatus}
                options={["idle", "operating", "maintenance", "fault"].map((v) => ({ value: v, label: v }))} />
              <TextField label="Current password" type="password" value={pw} onChange={setPw} required autoComplete="current-password" />
            </div>
            <button type="button" className="btn ghost small" style={{ marginTop: 10 }} disabled={!robotUid}
              onClick={async () => {
                try { await m.run(() => api.updateRobotOperationalStatus(robotUid, { operational_status: opStatus, current_password: pw }), "Operational status updated."); }
                catch (err) { m.showError(err); }
              }}>Update status</button>
          </Card>
        </div>
      </div>
    </ModuleShell>
  );
}
