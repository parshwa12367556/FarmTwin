import { api } from "../api";
import type { GenericRecord } from "../types";
import { asArray, fmtTime } from "../utils";
import { ModuleShell } from "../components/ModuleShell";
import { useModuleData } from "../components/hooks";
import { Badge, Card, EmptyState, JsonTable } from "../components/ui";

export function FM12_Iot() {
  const m = useModuleData({
    broker: () => api.iotBroker(),
    messages: () => api.iotMessages(50),
    integration: () => api.integrationStatus(),
    activities: () => api.recentActivities(20),
  });
  const broker = (m.data.broker || {}) as GenericRecord;
  const integration = (m.data.integration || {}) as GenericRecord;
  const checks = (integration.checks || {}) as Record<string, unknown>;
  const messages = asArray(m.data.messages as GenericRecord[]);
  const activities = asArray(m.data.activities as GenericRecord[]);

  return (
    <ModuleShell code="FM12" title="IoT and Communication Management"
      description="M12 MQTT broker status and IoT message log. Interim M07 SSE is active while MQTT integration is pending."
      loading={m.loading} success={m.notice} errors={m.errors} onRefresh={() => void m.refresh()}>
      <div className="ops-grid">
        <div className="detail-stack">
          <Card title="MQTT broker" subtitle="Live backend-reported integration state">
            <div className="kv-compact">
              <div><span className="muted">MQTT</span><Badge value={checks.mqtt ? String(checks.mqtt) : "not_integrated"} /></div>
              <div><span className="muted">SSE</span><Badge value={checks.sse ? String(checks.sse) : null} /></div>
              <div><span className="muted">Generated</span><b>{fmtTime(String(integration.generated_at ?? ""))}</b></div>
            </div>
            <h4 className="subhead">Broker configuration</h4>
            <JsonTable rows={asArray(broker.items as GenericRecord[])} empty="No MQTT broker configured." />
          </Card>
          <Card title="Recent backend activities" subtitle={`${activities.length} events`}>
            <JsonTable rows={activities} empty="No recent activities recorded." />
          </Card>
        </div>
        <Card title="IoT messages" subtitle={`${messages.length} messages`}>
          {messages.length === 0 ? <EmptyState icon="📨" title="No IoT messages" message="Messages ingested through the IoT pipeline appear here." /> :
            <JsonTable rows={messages} />}
        </Card>
      </div>
    </ModuleShell>
  );
}
