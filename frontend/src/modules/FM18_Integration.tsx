import { api } from "../api";
import type { GenericRecord } from "../types";
import { asArray, fmtTime } from "../utils";
import { ModuleShell } from "../components/ModuleShell";
import { useModuleData } from "../components/hooks";
import { Badge, Card, JsonTable } from "../components/ui";

export function FM18_Integration() {
  const m = useModuleData({
    status: () => api.integrationStatus(),
    permissions: () => api.permissions(),
  });
  const status = (m.data.status || {}) as GenericRecord;
  const checks = (status.checks || {}) as Record<string, unknown>;
  const permissions = asArray(m.data.permissions as { items?: GenericRecord[] });

  return (
    <ModuleShell code="FM18" title="Testing and System Integration"
      description="M18 live backend health checks, self-test trigger and authorization catalog."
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
        <Card title="Authorization catalog" subtitle={`${permissions.length} backend permissions`}>
          <JsonTable rows={permissions} empty="No permissions available." />
        </Card>
      </div>
    </ModuleShell>
  );
}
