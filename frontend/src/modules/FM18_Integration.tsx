import { api } from "../api";
import type { GenericRecord } from "../types";
import { asArray, fmtTime } from "../utils";
import { ModuleShell } from "../components/ModuleShell";
import { useModuleData } from "../components/hooks";
import { Badge, Card, EmptyState } from "../components/ui";
import { permissionOptions } from "../permissionLabels";

export function FM18_Integration() {
  const m = useModuleData({
    status: () => api.integrationStatus(),
    permissions: () => api.permissions(),
  });
  const status = (m.data.status || {}) as GenericRecord;
  const checks = (status.checks || {}) as Record<string, unknown>;
  const permissions = asArray(m.data.permissions as { items?: GenericRecord[] });

  return (
    <ModuleShell title="System Health & Diagnostics"
      description="Live service health checks, diagnostics trigger, and access permissions overview."
      loading={m.loading} success={m.notice} errors={m.errors} onRefresh={() => void m.refresh()}
      actions={<button type="button" className="btn primary small" onClick={async () => {
        try { await m.run(() => api.integrationSelfTest(), "Integration self-test completed."); }
        catch (err) { m.showError(err); }
      }}>Run self-test</button>}>
      <div className="ops-grid">
        <Card title="Integration health" subtitle={`Generated ${fmtTime(String(status.generated_at ?? ""))}`}>
          <div className="kv-compact">
            {Object.entries(checks).map(([k, v]) => (
              <div key={k}><span className="muted">{k}</span><Badge value={typeof v === "string" ? v : JSON.stringify(v)} /></div>
            ))}
          </div>
        </Card>
        <Card title="Access capabilities" subtitle={`${permissions.length} capabilities configured`}>
          {permissions.length === 0 ? <EmptyState icon="shield" title="No capabilities available" message="Access capabilities returned by the backend appear here." /> : (
            <ul className="perm-summary-list">
              {permissionOptions(permissions).map(({ id, label }) => <li key={id}>{label}</li>)}
            </ul>
          )}
        </Card>
      </div>
    </ModuleShell>
  );
}
