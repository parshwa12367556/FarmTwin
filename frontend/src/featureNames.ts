/**
 * Centralized user-facing feature names for FarmTwin.
 *
 * Keeps internal module/backend identifiers (M01-M22, FM01-FM22) completely
 * separate from the labels shown to farmers and clients.
 */
export const FEATURE_NAMES: Record<string, string> = {
  // Backend / module codes
  M01: "User & Access Management",
  M02: "Farm Robot & Device Management",
  M03: "Farm Dashboard",
  M04: "Soil Health Monitoring",
  M05: "Environmental Monitoring",
  M06: "Robot Movement & Control",
  M07: "GPS & Farm Mapping",
  M08: "Irrigation Management",
  M09: "Water Management",
  M10: "Solar & Power Management",
  M11: "Digital Twin",
  M12: "Device Connectivity (Deferred)",
  M13: "Alerts & Notifications",
  M14: "Farm Analytics",
  M15: "Reports & Export",
  M16: "System Settings",
  M17: "Safety & Fault Management",
  M18: "System Health & Diagnostics",
  M19: "Crop Disease Detection",
  M20: "Pest & Risk Detection",
  M21: "Nutrient & Fertilizer Advisory",
  M22: "Crop Protection Advisory",

  // Frontend view IDs
  FM01: "User & Access Management",
  FM02: "Farm Robot & Device Management",
  FM03: "Farm Dashboard",
  FM04: "Soil Health Monitoring",
  FM05: "Environmental Monitoring",
  FM06: "Robot Movement & Control",
  FM07: "GPS & Farm Mapping",
  FM08: "Irrigation Management",
  FM09: "Water Management",
  FM10: "Solar & Power Management",
  FM11: "Digital Twin",
  FM12: "Device Connectivity (Deferred)",
  FM13: "Alerts & Notifications",
  FM14: "Farm Analytics",
  FM15: "Reports & Export",
  FM16: "System Settings",
  FM17: "Safety & Fault Management",
  FM18: "System Health & Diagnostics",
  FM19: "Crop Disease Detection",
  FM20: "Pest & Risk Detection",
  FM21: "Nutrient & Fertilizer Advisory",
  FM22: "Crop Protection Advisory",
  SETUP: "Farm Boundary & Setup",
};

/** Friendly alert-source choices; values remain the backend module identifiers. */
export const ALERT_MODULE_OPTIONS: Array<{ value: string; label: string }> = Object.entries(FEATURE_NAMES)
  .filter(([k]) => /^M\d{2}$/.test(k))
  .map(([value, label]) => ({ value, label }));

/**
 * Keeps backend status/error messages farmer-friendly by translating internal
 * module codes into product language without changing API behavior.
 */
export function friendlyMessage(text: string | null | undefined): string {
  if (!text) return "";
  if (/Using interim .* in-process SSE event stream/i.test(text)) {
    return "Using the built-in live event stream. External MQTT device connectivity is not available yet.";
  }
  return text
    .replace(/\bF?(M\d{2})\b/g, (code) => FEATURE_NAMES[code] || "this feature")
    .replace(/\binterim_sse\b/gi, "built-in live event stream");
}

/**
 * Returns a farmer-friendly display name for an internal module code or
 * falls back to a formatted version of the raw identifier.
 */
export function featureLabel(code: string | null | undefined): string {
  if (!code) return "Unknown Feature";
  const key = code.trim().toUpperCase();
  if (FEATURE_NAMES[key]) return FEATURE_NAMES[key];
  // Handle common backend snake_case module names without showing raw codes
  return code
    .replace(/\bF?M[0O]?\d{1,2}\b/gi, "")
    .replace(/[_-]+/g, " ")
    .replace(/\s+/g, " ")
    .trim()
    .replace(/\b\w/g, (c) => c.toUpperCase()) || "Feature";
}
