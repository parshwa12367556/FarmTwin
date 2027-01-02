import type { GenericRecord } from "./types";

/**
 * Farmer-friendly names for backend permission identifiers.
 * Raw permission IDs stay in API requests and role state; they are never shown in the UI.
 */
const PERMISSION_LABELS: Record<string, string> = {
  "users:read": "View user accounts",
  "users:create": "Create user accounts",
  "users:update": "Edit user accounts and roles",
  "users:delete": "Delete or anonymise user accounts",
  "roles:read": "View roles",
  "roles:create": "Create roles",
  "roles:update": "Edit role details",
  "permissions:read": "View access permissions",
  "roles:manage_permissions": "Change permissions assigned to roles",
  "dashboard:view": "View dashboard and live farm data",
  "history:view": "View history and export reports",
  "advisory:view": "View farm advisories",
  "movement:control": "Send rover movement commands",
  "pump:control": "Switch the pump on or off",
  "alerts:manage": "Acknowledge or clear alerts",
  "ai:upload": "Upload images for AI screening",
  "fertilizer:submit": "Submit fertilizer input",
  "devices:manage": "Register, edit and disable devices",
  "locations:manage": "Create and update farm boundaries, zones and sensor positions",
  "settings:manage": "Change settings and thresholds",
};

function humanize(id: string): string {
  return id
    .replace(/[_-]+/g, " ")
    .replace(/\s+/g, " ")
    .trim()
    .replace(/\b\w/g, (c) => c.toUpperCase()) || "Additional access";
}

/** Prefer the backend's human-readable description, then the curated label map. */
export function permissionLabel(id: string, catalog: GenericRecord[] = []): string {
  const key = id.trim();
  const match = catalog.find((p) => String(p.name ?? p.permission ?? p.id) === key);
  const description = match ? String(match.description ?? "").trim() : "";
  if (description) return description;
  return PERMISSION_LABELS[key] || humanize(key.replace(/^[a-z]+:/i, ""));
}

/** Unique permission options derived from the live catalog, with friendly labels. */
export function permissionOptions(catalog: GenericRecord[]): Array<{ id: string; label: string }> {
  const byId = new Map<string, GenericRecord>();
  for (const row of catalog) {
    const id = String(row.name ?? row.permission ?? row.id ?? "").trim();
    if (id) byId.set(id, row);
  }
  return [...byId.entries()].map(([id, row]) => ({
    id,
    label: String(row.description ?? "").trim() || permissionLabel(id),
  }));
}
