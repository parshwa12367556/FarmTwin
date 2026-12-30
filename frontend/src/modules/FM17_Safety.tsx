import { useState, type FormEvent } from "react";
import { api } from "../api";
import type { GenericRecord } from "../types";
import { asArray, fmtTime } from "../utils";
import { ModuleShell } from "../components/ModuleShell";
import { useModuleData } from "../components/hooks";
import { DeviceAuthFields, useDeviceAuth } from "../components/DeviceAuthPicker";
import { Badge, Card, EmptyState, SelectField, TextField } from "../components/ui";

export function FM17_Safety({ onGoMovement }: { onGoMovement: () => void }) {
  const m = useModuleData({ faults: () => api.faults() });
  const dauth = useDeviceAuth();
  const [faultType, setFaultType] = useState("sensor");
  const [severity, setSeverity] = useState("warning");
  const [description, setDescription] = useState("");
  const faults = asArray(m.data.faults as GenericRecord[]);

  return (
    <ModuleShell code="FM17" title="Safety and Fault Management"
      description="M17 fault reporting, resolution and emergency stop controls."
      loading={m.loading} success={m.notice} errors={m.errors} onRefresh={() => void m.refresh()}
      actions={<button type="button" className="btn ghost small" onClick={onGoMovement}>Movement controls →</button>}>
      <div className="ops-grid">
        <Card title="Emergency stop" subtitle="Active device safety override (user-authorized)">
          <div className="form-stack">
            <DeviceAuthFields {...dauth} required={false} />
            <div className="row-actions">
              <button type="button" className="btn danger small" disabled={!dauth.deviceId} onClick={async () => {
                try { await m.run(() => api.emergencyStop(dauth.deviceId), "Emergency stop activated."); }
                catch (err) { m.showError(err); }
              }}>Activate E-Stop</button>
              <button type="button" className="btn ghost small" disabled={!dauth.deviceId} onClick={async () => {
                const pw = window.prompt("Current account password to reset emergency stop", "");
                if (pw === null) return;
                try { await m.run(() => api.emergencyStopReset(dauth.deviceId, pw), "Emergency stop reset."); }
                catch (err) { m.showError(err); }
              }}>Reset E-Stop</button>
            </div>
          </div>
        </Card>
        <Card title="Report fault" subtitle="Record a real safety or hardware fault">
          <form className="form-stack" onSubmit={async (e: FormEvent) => {
            e.preventDefault();
            try {
              await m.run(() => api.createFault({ fault_type: faultType, severity, description }), "Fault recorded.");
              setDescription("");
            } catch (err) { m.showError(err); }
          }}>
            <div className="form-row">
              <TextField label="Fault type" value={faultType} onChange={setFaultType} required />
              <SelectField label="Severity" value={severity} onChange={setSeverity}
                options={["warning", "critical", "emergency"].map((v) => ({ value: v, label: v }))} />
            </div>
            <TextField label="Description" value={description} onChange={setDescription} required />
            <button type="submit" className="btn primary">Report fault</button>
          </form>
        </Card>
      </div>
      <Card title="Safety faults" subtitle={`${faults.length} records`}>
        {!faults.length ? <EmptyState icon="⚠️" title="No faults" message="No safety faults have been reported." /> :
          <div className="entity-list">{faults.map((f, i) => (
            <div key={i} className="entity-row">
              <div><b>{String(f.fault_type ?? "Fault")}</b> <Badge value={f.severity ? String(f.severity) : null} />
                <div className="muted small">{String(f.description ?? "")} · {fmtTime(String(f.created_at ?? ""))} · {f.resolved_at ? "Resolved" : "Open"}</div>
              </div>
              {!f.resolved_at && <button type="button" className="btn ghost small" onClick={async () => {
                const note = window.prompt("Resolution note", "Inspected and resolved");
                if (note === null) return;
                try { await m.run(() => api.resolveFault(String(f.fault_id ?? f.id), note), "Fault resolved."); }
                catch (err) { m.showError(err); }
              }}>Resolve</button>}
            </div>
          ))}</div>}
      </Card>
    </ModuleShell>
  );
}
