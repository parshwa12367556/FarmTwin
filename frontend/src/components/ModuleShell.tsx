import type { ReactNode } from "react";
import { ErrorBanner, StatusMessage } from "./ui";

export function ModuleShell({
  code, title, description, loading, success, errors, onRefresh, actions, children,
}: {
  code: string;
  title: string;
  description: string;
  loading?: boolean;
  success?: string;
  errors?: Record<string, string>;
  onRefresh?: () => void;
  actions?: ReactNode;
  children: ReactNode;
}) {
  const messages = Object.values(errors || {}).filter(Boolean);
  return (
    <div className="module-view">
      <div className="page-head">
        <div>
          <div className="module-code">{code}</div>
          <h1>{title}</h1>
          <p className="muted">{description}</p>
        </div>
        <div className="head-controls">
          {actions}
          {onRefresh && <button type="button" className="btn ghost" onClick={onRefresh}>{loading ? "Loading…" : "Refresh"}</button>}
        </div>
      </div>
      <ErrorBanner message={messages[0] || ""} onRetry={onRefresh} />
      {messages.length > 1 && <StatusMessage kind="error" text={`Additional endpoint errors: ${messages.slice(1).join(" | ")}`} />}
      <StatusMessage kind="success" text={success || ""} />
      {children}
    </div>
  );
}
