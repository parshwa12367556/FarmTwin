import { useState, type FormEvent } from "react";
import { api } from "../api";
import type { GenericRecord } from "../types";
import { asArray, fmtTime } from "../utils";
import { ModuleShell } from "../components/ModuleShell";
import { useModuleData } from "../components/hooks";
import { Badge, Card, EmptyState, JsonTable, SelectField, TextField } from "../components/ui";

export interface AiModuleConfig {
  code: string;
  title: string;
  description: string;
  taskTypes: string[];
  advisoryCategories: string[];
  defaultTask: string;
  defaultCategory: string;
  scopeNote: string;
}

export function AiModuleView({ config }: { config: AiModuleConfig }) {
  const m = useModuleData({
    models: () => api.aiModels(),
    inferences: () => api.aiInferences(),
    advisories: () => api.aiAdvisories(),
  });
  const [subTab, setSubTab] = useState<"inferences" | "models" | "advisories">("inferences");
  const [taskType, setTaskType] = useState(config.defaultTask);
  const [modelName, setModelName] = useState("");
  const [modelVersion, setModelVersion] = useState("1.0");
  const [confidence, setConfidence] = useState("0.8");
  const [label, setLabel] = useState("");
  const [risk, setRisk] = useState("low");
  const [resultJson, setResultJson] = useState("");
  const [abstain, setAbstain] = useState(false);
  const [category, setCategory] = useState(config.defaultCategory);
  const [advTitle, setAdvTitle] = useState("");
  const [advText, setAdvText] = useState("");
  const [safetyNotice, setSafetyNotice] = useState("");

  const allModels = asArray(m.data.models as GenericRecord[]);
  const allInferences = asArray(m.data.inferences as GenericRecord[]);
  const allAdvisories = asArray(m.data.advisories as GenericRecord[]);
  const tasks = new Set(config.taskTypes.map((t) => t.toLowerCase()));
  const models = allModels.filter((r) => tasks.has(String(r.task_type ?? "").toLowerCase()));
  const inferences = allInferences.filter((r) => tasks.has(String(r.task_type ?? "").toLowerCase()));
  const advisories = allAdvisories.filter((r) => config.advisoryCategories.includes(String(r.category ?? "").toLowerCase()));

  return (
    <ModuleShell code={config.code} title={config.title}
      description={config.description}
      loading={m.loading} success={m.notice} errors={m.errors} onRefresh={() => void m.refresh()}>
      <div className="notice notice-info" style={{ marginBottom: 16 }}>
        <div>
          <b>Model integration status: awaiting verified model API</b>
          <p className="small" style={{ marginTop: 4 }}>{config.scopeNote} Selected model families: TabPFN (structured agricultural data), LSTM (time-series forecasting), and YOLO (image-based crop, plant, weed, pest and disease detection). The backend currently exposes model registration, inference recording and advisory endpoints; it does not expose an image-upload or model-execution endpoint. No predictions, confidence scores or classification results are synthesized here.</p>
        </div>
      </div>
      <div className="tabs">
        {(["inferences", "models", "advisories"] as const).map((k) => (
          <button key={k} type="button" className={subTab === k ? "active" : ""} onClick={() => setSubTab(k)}>
            {k === "inferences" ? "Recorded inferences" : k === "models" ? "Registered models" : "Advisories"}
          </button>
        ))}
      </div>
      <div className="ops-grid">
        <Card title={subTab === "inferences" ? "Record inference result" : subTab === "models" ? "Register AI model" : "Create advisory"}
          subtitle="All records are persisted through the backend AI endpoints">
          {subTab === "inferences" && <form className="form-stack" onSubmit={async (e: FormEvent) => {
            e.preventDefault();
            let result: unknown = undefined;
            try {
              if (resultJson.trim()) result = JSON.parse(resultJson);
              await m.run(() => api.createAiInference({
                task_type: taskType, model_name: modelName || undefined, confidence: Number(confidence),
                prediction_label: label || undefined, risk_level: risk,
                ...(result ? { result } : {}), abstain,
              }), "Inference recorded.");
              setLabel(""); setResultJson("");
            } catch (err) { m.showError(err); }
          }}>
            <SelectField label="Task type" value={taskType} onChange={setTaskType}
              options={config.taskTypes.map((t) => ({ value: t, label: t }))} />
            <div className="form-row">
              <TextField label="Model name" value={modelName} onChange={setModelName} />
              <TextField label="Confidence (0–1)" type="number" step="any" min={0} max={1} value={confidence} onChange={setConfidence} required />
              <SelectField label="Risk level" value={risk} onChange={setRisk}
                options={["low", "medium", "high", "critical"].map((v) => ({ value: v, label: v }))} />
            </div>
            <TextField label="Prediction label" value={label} onChange={setLabel} />
            <TextField label="Result (JSON, optional)" value={resultJson} onChange={setResultJson} placeholder='{"class": "..."}' />
            <label className="check-row"><input type="checkbox" checked={abstain} onChange={(e) => setAbstain(e.target.checked)} /> Model abstained</label>
            <button type="submit" className="btn primary">Record inference</button>
          </form>}
          {subTab === "models" && <form className="form-stack" onSubmit={async (e: FormEvent) => {
            e.preventDefault();
            try {
              await m.run(() => api.createAiModel({
                model_name: modelName, model_version: modelVersion, task_type: taskType,
                confidence_threshold: Number(confidence),
              }), "AI model registered.");
              setModelName("");
            } catch (err) { m.showError(err); }
          }}>
            <div className="form-row">
              <TextField label="Model name" value={modelName} onChange={setModelName} required />
              <TextField label="Version" value={modelVersion} onChange={setModelVersion} required />
            </div>
            <SelectField label="Task type" value={taskType} onChange={setTaskType}
              options={config.taskTypes.map((t) => ({ value: t, label: t }))} />
            <TextField label="Confidence threshold (0–1)" type="number" step="any" min={0} max={1} value={confidence} onChange={setConfidence} required />
            <button type="submit" className="btn primary">Register model</button>
          </form>}
          {subTab === "advisories" && <form className="form-stack" onSubmit={async (e: FormEvent) => {
            e.preventDefault();
            try {
              await m.run(() => api.createAiAdvisory({
                category, title: advTitle, recommendation_text: advText,
                safety_notice: safetyNotice || undefined,
              }), "Advisory created.");
              setAdvTitle(""); setAdvText(""); setSafetyNotice("");
            } catch (err) { m.showError(err); }
          }}>
            <SelectField label="Category" value={category} onChange={setCategory}
              options={config.advisoryCategories.map((c) => ({ value: c, label: c }))} />
            <TextField label="Title" value={advTitle} onChange={setAdvTitle} required />
            <TextField label="Recommendation" value={advText} onChange={setAdvText} required />
            <TextField label="Safety notice (optional)" value={safetyNotice} onChange={setSafetyNotice} />
            <button type="submit" className="btn primary">Create advisory</button>
          </form>}
        </Card>

        <div className="detail-stack">
          <Card title="Recorded inferences" subtitle={`${inferences.length} records`}>
            {!inferences.length ? <EmptyState icon="shield" title="No inferences" message="Record real inference outputs for this module's task types." /> :
              <div className="entity-list">{inferences.map((r, i) => (
                <div key={i} className="entity-row">
                  <div><b>{String(r.prediction_label ?? r.task_type ?? "Inference")}</b> <Badge value={r.risk_level ? String(r.risk_level) : null} />
                    <div className="muted small">{String(r.task_type ?? "")} · confidence {String(r.confidence ?? "")} · {fmtTime(String(r.created_at ?? ""))}</div>
                  </div>
                </div>
              ))}</div>}
          </Card>
          <Card title="Registered models" subtitle={`${models.length} registered`}>
            <JsonTable rows={models} empty="No models registered for these task types." />
          </Card>
          <Card title="Advisories" subtitle={`${advisories.length} records`}>
            <JsonTable rows={advisories} empty="No advisories for this module yet." />
          </Card>
        </div>
      </div>
    </ModuleShell>
  );
}
