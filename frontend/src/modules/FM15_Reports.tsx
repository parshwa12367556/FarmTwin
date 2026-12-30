import { useState, type FormEvent } from "react";
import { api } from "../api";
import type { GenericRecord } from "../types";
import { asArray, downloadBlob, fmtTime } from "../utils";
import { ModuleShell } from "../components/ModuleShell";
import { useModuleData } from "../components/hooks";
import { Badge, Card, EmptyState, SelectField, TextField } from "../components/ui";

export function FM15_Reports() {
  const m = useModuleData({ reports: () => api.reports() });
  const [reportType, setReportType] = useState("summary");
  const [format, setFormat] = useState("json");
  const [filterJson, setFilterJson] = useState("");
  const [downloadError, setDownloadError] = useState("");

  const reports = asArray(m.data.reports as GenericRecord[]);

  async function download(uid: string, fmt: string) {
    setDownloadError("");
    try {
      const blob = await api.downloadReport(uid);
      downloadBlob(blob, `farmtwin-report-${uid}.${fmt}`);
    } catch (err) {
      setDownloadError(err instanceof Error ? err.message : "Download failed");
    }
  }

  return (
    <ModuleShell code="FM15" title="Reports and Export"
      description="M15 backend-generated reports in CSV, JSON and PDF format — no client-side data fabrication."
      loading={m.loading} success={m.notice} errors={m.errors} onRefresh={() => void m.refresh()}>
      <div className="ops-grid">
        <Card title="Generate report" subtitle="M15 report request">
          <form className="form-stack" onSubmit={async (e: FormEvent) => {
            e.preventDefault();
            try {
              let filter: unknown = undefined;
              if (filterJson.trim()) filter = JSON.parse(filterJson);
              await m.run(() => api.createReport({ report_type: reportType, format, ...(filter ? { filter } : {}) }), "Report generated.");
            } catch (err) { m.showError(err); }
          }}>
            <div className="form-row">
              <TextField label="Report type" value={reportType} onChange={setReportType} required />
              <SelectField label="Format" value={format} onChange={setFormat}
                options={["json", "csv", "pdf"].map((v) => ({ value: v, label: v }))} />
            </div>
            <TextField label="Optional filter (JSON)" value={filterJson} onChange={setFilterJson} placeholder='{"limit": 100}' />
            <button type="submit" className="btn primary">Generate report</button>
          </form>
          {downloadError && <p className="error-banner" style={{ marginTop: 12 }}>{downloadError}</p>}
        </Card>
        <Card title="Generated reports" subtitle={`${reports.length} artifacts`}>
          {!reports.length ? <EmptyState icon="📄" title="No reports" message="Generate a report to see downloadable artifacts." /> :
            <div className="entity-list">{reports.map((r, i) => (
              <div key={i} className="entity-row">
                <div><b>{String(r.report_type ?? "Report")}</b> <Badge value={r.status ? String(r.status) : null} />
                  <div className="muted small">{String(r.format ?? "")} · {fmtTime(String(r.created_at ?? ""))}</div>
                </div>
                {r.report_uid ? <button type="button" className="btn ghost small"
                  onClick={() => void download(String(r.report_uid), String(r.format ?? "json"))}>Download</button> : null}
              </div>
            ))}</div>}
        </Card>
      </div>
    </ModuleShell>
  );
}
