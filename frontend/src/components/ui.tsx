import type { ReactNode } from "react";
import { fmtVal, pretty, statusTone } from "../utils";
import { Icon } from "./icons";
import { friendlyMessage } from "../featureNames";

export function Badge({ value, children }: { value?: string | null; children?: ReactNode }) {
  const label = children ?? pretty(value);
  return <span className={`badge tone-${statusTone(value)}`}>{label}</span>;
}

export function Card({
  title, subtitle, actions, children, className = "",
}: {
  title?: ReactNode;
  subtitle?: ReactNode;
  actions?: ReactNode;
  children?: ReactNode;
  className?: string;
}) {
  return (
    <section className={`card ${className}`}>
      {(title || actions) && (
        <header className="card-head">
          <div>
            {title && <h3>{title}</h3>}
            {subtitle && <p className="muted small">{subtitle}</p>}
          </div>
          {actions && <div className="card-actions">{actions}</div>}
        </header>
      )}
      {children}
    </section>
  );
}

export function EmptyState({
  icon = "leaf", title, message, action,
}: {
  icon?: string;
  title: string;
  message: string;
  action?: ReactNode;
}) {
  return (
    <div className="empty-state">
      <div className="empty-icon" aria-hidden="true"><Icon name={icon} size={22} /></div>
      <h4>{title}</h4>
      <p className="muted">{message}</p>
      {action && <div className="empty-action">{action}</div>}
    </div>
  );
}

export function Loading({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="loading-row">
      <span className="spinner" aria-hidden="true" />
      <span>{label}</span>
    </div>
  );
}

export function ErrorBanner({ message, onRetry }: { message: string; onRetry?: () => void }) {
  if (!message) return null;
  return (
    <div className="error-banner" role="alert">
      <span>{friendlyMessage(message)}</span>
      {onRetry && <button type="button" className="link-btn" onClick={onRetry}>Retry</button>}
    </div>
  );
}

export function StatTile({
  label, value, unit, hint, tone,
}: {
  label: string;
  value: unknown;
  unit?: string | null;
  hint?: ReactNode;
  tone?: string;
}) {
  return (
    <div className={`stat-tile ${tone ? `tone-${statusTone(tone)}` : ""}`}>
      <span className="stat-label">{label}</span>
      <span className="stat-value">{fmtVal(value, unit)}</span>
      {hint && <span className="stat-hint">{hint}</span>}
    </div>
  );
}

export function KeyValue({ pairs }: { pairs: Array<[string, ReactNode]> }) {
  return (
    <dl className="kv-grid">
      {pairs.map(([k, v]) => (
        <div key={k}>
          <dt>{k}</dt>
          <dd>{v ?? "—"}</dd>
        </div>
      ))}
    </dl>
  );
}

export function JsonTable({ rows, empty }: { rows: Record<string, unknown>[]; empty?: string }) {
  if (!rows.length) {
    return <EmptyState title="No records" message={empty ?? "No data has been recorded for this resource yet."} />;
  }
  const allKeys = Array.from(new Set(rows.flatMap((r) => Object.keys(r))))
    .filter((k) => !k.toLowerCase().includes("secret") && !k.toLowerCase().includes("password") && !k.toLowerCase().includes("token"));
  const hasValue = (k: string) => rows.some((r) => r[k] !== null && r[k] !== undefined && r[k] !== "");
  const keys = [...allKeys.filter(hasValue), ...allKeys.filter((k) => !hasValue(k))].slice(0, 8);
  return (
    <div className="table-wrap">
      <table className="data-table">
        <thead>
          <tr>{keys.map((k) => <th key={k}>{pretty(k)}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>
              {keys.map((k) => (
                <td key={k}>
                  {typeof row[k] === "object" && row[k] !== null
                    ? <code className="small">{JSON.stringify(row[k]).slice(0, 120)}</code>
                    : fmtVal(row[k])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function TextField({
  label, value, onChange, placeholder, type = "text", required, min, max, step, hint, disabled,
  autoComplete, inputMode,
}: {
  label: string;
  value: string | number;
  onChange: (v: string) => void;
  placeholder?: string;
  type?: string;
  required?: boolean;
  min?: number;
  max?: number;
  step?: string | number;
  hint?: string;
  disabled?: boolean;
  autoComplete?: string;
  inputMode?: "text" | "numeric" | "decimal" | "tel" | "email";
}) {
  return (
    <label className="field">
      <span>{label}{required && <em aria-hidden="true"> *</em>}</span>
      <input
        type={type} value={value} placeholder={placeholder} required={required}
        min={min} max={max} step={step} disabled={disabled}
        autoComplete={autoComplete} inputMode={inputMode}
        onChange={(e) => onChange(e.target.value)}
      />
      {hint && <small className="muted">{hint}</small>}
    </label>
  );
}

export function SelectField({
  label, value, onChange, options, required, hint,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  options: Array<{ value: string; label: string }>;
  required?: boolean;
  hint?: string;
}) {
  return (
    <label className="field">
      <span>{label}{required && <em aria-hidden="true"> *</em>}</span>
      <select value={value} required={required} onChange={(e) => onChange(e.target.value)}>
        {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
      </select>
      {hint && <small className="muted">{hint}</small>}
    </label>
  );
}

export function StatusMessage({ kind, text }: { kind: "error" | "success" | "info"; text: string }) {
  if (!text) return null;
  return <div className={`notice notice-${kind}`} role={kind === "error" ? "alert" : "status"}>{friendlyMessage(text)}</div>;
}
