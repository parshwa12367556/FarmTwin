import { useState, type FormEvent } from "react";
import { api } from "../api";
import type { GenericRecord } from "../types";
import { asArray } from "../utils";
import { ModuleShell } from "../components/ModuleShell";
import { useModuleData } from "../components/hooks";
import { Card, EmptyState, JsonTable, TextField } from "../components/ui";

export function FM16_Settings() {
  const m = useModuleData({
    system: () => api.systemSettings(),
    user: () => api.userSettings(),
  });
  const [sysKey, setSysKey] = useState("");
  const [sysVal, setSysVal] = useState("");
  const [usrKey, setUsrKey] = useState("");
  const [usrVal, setUsrVal] = useState("");

  const system = asArray((m.data.system as { items?: GenericRecord[] })?.items);
  const user = asArray((m.data.user as { items?: GenericRecord[] })?.items);

  return (
    <ModuleShell code="FM16" title="Settings and Configuration"
      description="M16 system settings, user preferences and application configuration stored in the backend."
      loading={m.loading} success={m.notice} errors={m.errors} onRefresh={() => void m.refresh()}>
      <div className="ops-grid">
        <Card title="System settings" subtitle={`${system.length} entries`}>
          <JsonTable rows={system} empty="No system settings." />
          <form className="form-stack subform" onSubmit={async (e: FormEvent) => {
            e.preventDefault();
            try { await m.run(() => api.updateSystemSetting(sysKey, { value: sysVal }), "System setting updated."); setSysKey(""); setSysVal(""); }
            catch (err) { m.showError(err); }
          }}>
            <h4 className="subhead">Update system setting</h4>
            <div className="form-row">
              <TextField label="Key" value={sysKey} onChange={setSysKey} required />
              <TextField label="Value" value={sysVal} onChange={setSysVal} required />
            </div>
            <button type="submit" className="btn ghost small">Save setting</button>
          </form>
        </Card>
        <Card title="User preferences" subtitle={`${user.length} entries`}>
          {!user.length ? <EmptyState icon="⚙️" title="No user preferences" message="Save a preference to personalize your session." /> :
            <JsonTable rows={user} />}
          <form className="form-stack subform" onSubmit={async (e: FormEvent) => {
            e.preventDefault();
            try { await m.run(() => api.updateUserSetting(usrKey, { value: usrVal }), "User setting saved."); setUsrKey(""); setUsrVal(""); }
            catch (err) { m.showError(err); }
          }}>
            <h4 className="subhead">Save user preference</h4>
            <div className="form-row">
              <TextField label="Key" value={usrKey} onChange={setUsrKey} required />
              <TextField label="Value" value={usrVal} onChange={setUsrVal} required />
            </div>
            <button type="submit" className="btn ghost small">Save preference</button>
          </form>
        </Card>
      </div>
    </ModuleShell>
  );
}
