import { useState, type FormEvent } from "react";
import { api, saveDeviceSecret } from "../api";
import type { GenericRecord } from "../types";
import { asArray, fmtAgo, fmtTime } from "../utils";
import { ModuleShell } from "../components/ModuleShell";
import { useModuleData } from "../components/hooks";
import { Badge, Card, EmptyState, JsonTable, SelectField, StatusMessage, TextField } from "../components/ui";

export function FM02_RobotsDevices({ onGoSetup }: { onGoSetup: () => void }) {
  const m = useModuleData({
    robots: () => api.robots(100),
    devices: () => api.devices(100),
  });
  const [robotName, setRobotName] = useState("");
  const [robotModel, setRobotModel] = useState("");
  const [deviceName, setDeviceName] = useState("");
  const [deviceType, setDeviceType] = useState("rover");
  const [firmware, setFirmware] = useState("");
  const [robotUid, setRobotUid] = useState("");
  const [password, setPassword] = useState("");
  const [newSecret, setNewSecret] = useState<{ id: string; secret: string } | null>(null);
  const [selectedRobot, setSelectedRobot] = useState("");
  const [selectedDevice, setSelectedDevice] = useState("");
  const [detail, setDetail] = useState<Record<string, unknown>>({});
  const [detailError, setDetailError] = useState("");

  const robots = asArray(m.data.robots as { items?: GenericRecord[] });
  const devices = asArray(m.data.devices as { items?: GenericRecord[] });

  async function inspectDevice(id: string) {
    setSelectedDevice(id);
    setDetailError("");
    const [info, hb, ctrl, cred, assoc] = await Promise.allSettled([
      api.device(id), api.heartbeats(id, 20), api.controlState(id), api.deviceCredentials(id), api.deviceAssociations(id),
    ]);
    setDetail({
      device: info.status === "fulfilled" ? info.value : null,
      heartbeats: hb.status === "fulfilled" ? asArray(hb.value) : [],
      control_state: ctrl.status === "fulfilled" ? ctrl.value : null,
      credentials: cred.status === "fulfilled" ? asArray(cred.value) : [],
      associations: assoc.status === "fulfilled" ? asArray(assoc.value) : [],
    });
    if (info.status === "rejected") setDetailError(info.reason instanceof Error ? info.reason.message : "Device inspection failed");
  }

  return (
    <ModuleShell code="FM02" title="Robot and Device Management"
      description="M02 registry: robots, ESP32 devices, credentials, associations, heartbeats and connectivity."
      loading={m.loading} success={m.notice} errors={m.errors} onRefresh={() => void m.refresh()}
      actions={<button type="button" className="btn ghost small" onClick={onGoSetup}>Real data setup →</button>}>
      <div className="ops-grid">
        <div className="detail-stack">
          <Card title="Register robot" subtitle="Requires current account password">
            <form className="form-stack" onSubmit={async (e: FormEvent) => {
              e.preventDefault();
              try {
                await m.run(() => api.createRobot({ name: robotName, model: robotModel || undefined, current_password: password }), "Robot registered.");
                setRobotName(""); setRobotModel("");
              } catch (err) { m.showError(err); }
            }}>
              <TextField label="Robot name" value={robotName} onChange={setRobotName} required />
              <TextField label="Model" value={robotModel} onChange={setRobotModel} />
              <TextField label="Current password" type="password" value={password} onChange={setPassword} required autoComplete="current-password" />
              <button type="submit" className="btn primary">Register robot</button>
            </form>
          </Card>
          <Card title="Register ESP32 device" subtitle="A one-time device secret is generated on creation">
            <form className="form-stack" onSubmit={async (e: FormEvent) => {
              e.preventDefault();
              try {
                const res = await m.run(() => api.createDevice({
                  name: deviceName, device_type: deviceType as "rover" | "simulator",
                  firmware_version: firmware || undefined, robot_uid: robotUid || undefined,
                  current_password: password,
                }), "Device registered.");
                if (res && typeof res === "object" && "device_secret" in res) {
                  const secret = String((res as GenericRecord).device_secret);
                  const id = String((res as GenericRecord).device_id ?? "");
                  if (id) saveDeviceSecret(id, secret);
                  setNewSecret({ id, secret });
                }
                setDeviceName(""); setFirmware("");
              } catch (err) { m.showError(err); }
            }}>
              <TextField label="Device name" value={deviceName} onChange={setDeviceName} required />
              <div className="form-row">
                <SelectField label="Type" value={deviceType} onChange={setDeviceType}
                  options={[{ value: "rover", label: "Rover" }, { value: "simulator", label: "Simulator" }]} />
                <TextField label="Firmware version" value={firmware} onChange={setFirmware} placeholder="1.0.0" />
              </div>
              <SelectField label="Associated robot" value={robotUid} onChange={setRobotUid}
                options={[{ value: "", label: "None" }, ...robots.map((r) => ({ value: String(r.robot_uid), label: `${r.name} (${r.robot_uid})` }))]} />
              <TextField label="Current password" type="password" value={password} onChange={setPassword} required autoComplete="current-password" />
              <button type="submit" className="btn primary">Register device</button>
            </form>
            {newSecret && <div className="secret-box">
              <b>One-time secret for {newSecret.id}</b>
              <p className="small muted">Copy into device firmware; used as X-Device-Secret for telemetry ingestion.</p>
              <code>{newSecret.secret}</code>
              <button type="button" className="btn ghost small" onClick={() => setNewSecret(null)}>Dismiss</button>
            </div>}
          </Card>
        </div>

        <div className="detail-stack">
          <Card title="Robots" subtitle={`${robots.length} registered`}>
            {robots.length === 0 ? <EmptyState icon="🤖" title="No robots" message="Register a robot to link devices and commands." /> :
              <div className="entity-list">{robots.map((r, i) => (
                <div key={i} className="entity-row">
                  <div><b>{String(r.name)}</b> <Badge value={r.status ? String(r.status) : null} /> <Badge value={r.operational_status ? String(r.operational_status) : null} />
                    <div className="muted small">{String(r.robot_uid)} · {String(r.model ?? "No model")}</div>
                  </div>
                  <button type="button" className="btn ghost small" onClick={() => setSelectedRobot(String(r.robot_uid))}>Inspect</button>
                </div>
              ))}</div>}
            {selectedRobot && <div className="subform">
              <h4 className="subhead">Robot details · {selectedRobot}</h4>
              <button type="button" className="btn ghost small" onClick={async () => {
                const [info, users, loc] = await Promise.allSettled([
                  api.robot(selectedRobot), api.robotUsers(selectedRobot), api.robotLocation(selectedRobot),
                ]);
                setDetail({
                  robot: info.status === "fulfilled" ? info.value : null,
                  users: users.status === "fulfilled" ? asArray(users.value) : [],
                  location: loc.status === "fulfilled" ? loc.value : null,
                });
              }}>Load details</button>
              {Object.keys(detail).length > 0 && <JsonTable rows={[detail]} />}
            </div>}
          </Card>

          <Card title="Devices" subtitle={`${devices.length} registered`}>
            {devices.length === 0 ? <EmptyState icon="📡" title="No devices" message="Register an ESP32 device to ingest telemetry." /> :
              <div className="entity-list">{devices.map((d, i) => (
                <div key={i} className="entity-row">
                  <div><b>{String(d.name ?? d.device_id)}</b> <Badge value={d.status ? String(d.status) : null} /> <Badge value={d.connectivity_status ? String(d.connectivity_status) : null} />
                    <div className="muted small">{String(d.device_id)} · last seen {fmtAgo(String(d.last_seen_at ?? ""))}</div>
                  </div>
                  <button type="button" className="btn ghost small" onClick={() => void inspectDevice(String(d.device_id))}>Inspect</button>
                </div>
              ))}</div>}
          </Card>

          {selectedDevice && <Card title={`Device inspection · ${selectedDevice}`}>
            <StatusMessage kind="error" text={detailError} />
            {Boolean(detail.credentials) && <div className="row-actions" style={{ marginBottom: 12 }}>
              <button type="button" className="btn ghost small" onClick={async () => {
                const pw = window.prompt("Current account password to rotate device secret", "");
                if (pw === null) return;
                try {
                  const res = await m.run(() => api.rotateDeviceCredential(selectedDevice, pw), "Device secret rotated.");
                  if (res && typeof res === "object" && "device_secret" in res) {
                    const s = String((res as GenericRecord).device_secret);
                    saveDeviceSecret(selectedDevice, s);
                    setNewSecret({ id: selectedDevice, secret: s });
                  }
                  void inspectDevice(selectedDevice);
                } catch (err) { m.showError(err); }
              }}>Rotate secret</button>
              <button type="button" className="btn ghost small" onClick={() => void inspectDevice(selectedDevice)}>Refresh inspection</button>
            </div>}
            <h4 className="subhead">Heartbeats ({asArray(detail.heartbeats as GenericRecord[]).length})</h4>
            <JsonTable rows={asArray(detail.heartbeats as GenericRecord[])} empty="No heartbeats recorded." />
            <h4 className="subhead">Control state</h4>
            <JsonTable rows={detail.control_state ? [detail.control_state as GenericRecord] : []} empty="No control state yet." />
            <h4 className="subhead">Associations & credentials</h4>
            <JsonTable rows={[
              ...asArray(detail.associations as GenericRecord[]),
              ...asArray(detail.credentials as GenericRecord[]).map((c) => ({ ...c, secret_hash: "[redacted]" })),
            ]} empty="No associations or credentials." />
          </Card>}
        </div>
      </div>
    </ModuleShell>
  );
}
