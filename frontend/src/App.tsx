import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api, clearSession, getAccessToken, setUnauthorizedHandler } from "./api";
import type { GenericRecord, TwinFarmSummary, UserProfile } from "./types";
import { fmtAgo, pretty } from "./utils";
import { Dashboard } from "./components/Dashboard";
import { Login } from "./components/Login";
import { SetupView } from "./components/SetupView";
import { TwinView } from "./components/TwinView";
import { EmptyState, ErrorBanner, Loading } from "./components/ui";
import { FM01_AuthUsers } from "./modules/FM01_AuthUsers";
import { FM02_RobotsDevices } from "./modules/FM02_RobotsDevices";
import { FM04_Soil } from "./modules/FM04_Soil";
import { FM05_Environment } from "./modules/FM05_Environment";
import { FM06_Movement } from "./modules/FM06_Movement";
import { FM07_GpsMapping } from "./modules/FM07_GpsMapping";
import { FM08_Irrigation } from "./modules/FM08_Irrigation";
import { FM09_Water } from "./modules/FM09_Water";
import { FM10_Power } from "./modules/FM10_Power";
import { FM12_Iot } from "./modules/FM12_Iot";
import { FM13_Alerts } from "./modules/FM13_Alerts";
import { FM14_Analytics } from "./modules/FM14_Analytics";
import { FM15_Reports } from "./modules/FM15_Reports";
import { FM16_Settings } from "./modules/FM16_Settings";
import { FM17_Safety } from "./modules/FM17_Safety";
import { FM18_Integration } from "./modules/FM18_Integration";
import { AiModuleView } from "./modules/AiModuleView";
import { AI_MODULE_CONFIGS } from "./modules/AiConfigs";

import { FEATURE_NAMES } from "./featureNames";

type ModuleId =
  | "FM01" | "FM02" | "FM03" | "FM04" | "FM05" | "FM06" | "FM07" | "FM08"
  | "FM09" | "FM10" | "FM11" | "FM12" | "FM13" | "FM14" | "FM15" | "FM16"
  | "FM17" | "FM18" | "FM19" | "FM20" | "FM21" | "FM22" | "SETUP";

const MODULES: ModuleId[] = [
  "FM01", "FM02", "FM03", "FM04", "FM05", "FM06", "FM07", "FM08",
  "FM09", "FM10", "FM11", "FM12", "FM13", "FM14", "FM15", "FM16",
  "FM17", "FM18", "FM19", "FM20", "FM21", "FM22", "SETUP",
];

interface NavItem {
  id: ModuleId;
  label: string;
  icon: string;
  permission: string;
  code: string;
}

interface NavSection {
  key: string;
  label: string;
  icon: string;
  items: NavItem[];
}

/** Top-level sidebar sections using farmer-friendly feature names. Deferred IoT (MQTT) is not exposed. */
const NAV_SECTIONS: NavSection[] = [
  {
    key: "overview", label: "Overview", icon: "◫",
    items: [{ id: "FM03", label: FEATURE_NAMES.FM03, icon: "◫", permission: "dashboard:view", code: "" }],
  },
  {
    key: "farm-management", label: "Farm Management", icon: "🌾",
    items: [
      { id: "SETUP", label: "Add Farm GPS Boundary", icon: "🧭", permission: "locations:manage", code: "" },
      { id: "FM07", label: FEATURE_NAMES.FM07, icon: "🗺️", permission: "dashboard:view", code: "" },
    ],
  },
  {
    key: "robot-management", label: "Robot Management", icon: "🤖",
    items: [
      { id: "FM02", label: FEATURE_NAMES.FM02, icon: "🤖", permission: "dashboard:view", code: "" },
    ],
  },
  {
    key: "monitoring", label: "Monitoring", icon: "🌱",
    items: [
      { id: "FM04", label: FEATURE_NAMES.FM04, icon: "💧", permission: "dashboard:view", code: "" },
      { id: "FM05", label: FEATURE_NAMES.FM05, icon: "🌤️", permission: "dashboard:view", code: "" },
    ],
  },
  {
    key: "operations", label: "Operations", icon: "🕹️",
    items: [
      { id: "FM06", label: FEATURE_NAMES.FM06, icon: "🕹️", permission: "dashboard:view", code: "" },
      { id: "FM08", label: FEATURE_NAMES.FM08, icon: "🚿", permission: "dashboard:view", code: "" },
      { id: "FM09", label: FEATURE_NAMES.FM09, icon: "🛢️", permission: "dashboard:view", code: "" },
      { id: "FM10", label: FEATURE_NAMES.FM10, icon: "🔋", permission: "dashboard:view", code: "" },
    ],
  },
  {
    key: "digital-twin", label: "Digital Twin", icon: "◈",
    items: [{ id: "FM11", label: FEATURE_NAMES.FM11, icon: "◈", permission: "dashboard:view", code: "" }],
  },
  {
    key: "analytics", label: "Analytics", icon: "📈",
    items: [{ id: "FM14", label: FEATURE_NAMES.FM14, icon: "📈", permission: "history:view", code: "" }],
  },
  {
    key: "reports", label: "Reports", icon: "📄",
    items: [{ id: "FM15", label: FEATURE_NAMES.FM15, icon: "📄", permission: "history:view", code: "" }],
  },
  {
    key: "ai-advisory", label: "AI & Advisory", icon: "🌿",
    items: [
      { id: "FM19", label: FEATURE_NAMES.FM19, icon: "🌿", permission: "advisory:view", code: "" },
      { id: "FM20", label: FEATURE_NAMES.FM20, icon: "🐛", permission: "advisory:view", code: "" },
      { id: "FM21", label: FEATURE_NAMES.FM21, icon: "🧪", permission: "advisory:view", code: "" },
      { id: "FM22", label: FEATURE_NAMES.FM22, icon: "📋", permission: "advisory:view", code: "" },
    ],
  },
  {
    key: "notifications", label: "Notifications", icon: "🔔",
    items: [
      { id: "FM13", label: FEATURE_NAMES.FM13, icon: "🔔", permission: "dashboard:view", code: "" },
      { id: "FM17", label: FEATURE_NAMES.FM17, icon: "⚠️", permission: "dashboard:view", code: "" },
    ],
  },
  {
    key: "settings", label: "Settings", icon: "⚙️",
    items: [{ id: "FM16", label: FEATURE_NAMES.FM16, icon: "⚙️", permission: "settings:manage", code: "" }],
  },
  {
    key: "administration", label: "Administration", icon: "👤",
    items: [
      { id: "FM01", label: FEATURE_NAMES.FM01, icon: "👤", permission: "users:read", code: "" },
      { id: "FM18", label: FEATURE_NAMES.FM18, icon: "🔌", permission: "dashboard:view", code: "" },
    ],
  },
];

const ALL_ITEMS: NavItem[] = NAV_SECTIONS.flatMap((s) => s.items);
const ITEM_BY_ID = new Map(ALL_ITEMS.map((i) => [i.id, i]));
const SECTION_BY_ID = new Map<ModuleId, NavSection>(
  ALL_ITEMS.map((i) => [i.id, NAV_SECTIONS.find((s) => s.items.includes(i))!]),
);

function hasPermission(user: UserProfile, permission: string): boolean {
  return user.role === "administrator" || user.permissions.includes(permission);
}

function accessibleSections(user: UserProfile): NavSection[] {
  return NAV_SECTIONS
    .map((s) => ({ ...s, items: s.items.filter((i) => hasPermission(user, i.permission)) }))
    .filter((s) => s.items.length > 0);
}

function moduleFromHash(): ModuleId {
  if (typeof window === "undefined") return "FM03";
  const h = window.location.hash.replace(/^#/, "").toUpperCase() as ModuleId;
  return MODULES.includes(h) ? h : "FM03";
}

function initials(name: string): string {
  return name.trim().slice(0, 2).toUpperCase() || "FT";
}

export function App() {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [booting, setBooting] = useState(true);
  const [tab, setTab] = useState<ModuleId>(moduleFromHash);
  const [navOpen, setNavOpen] = useState(false);
  const [navQuery, setNavQuery] = useState("");
  const [expanded, setExpanded] = useState<string[]>([]);
  const [farms, setFarms] = useState<TwinFarmSummary[]>([]);
  const [selectedFarmId, setSelectedFarmId] = useState<number | null>(null);
  const [farmStatus, setFarmStatus] = useState<"loading" | "ready" | "error">("loading");
  const [farmError, setFarmError] = useState("");
  const [notifications, setNotifications] = useState<GenericRecord[]>([]);
  const [notifStatus, setNotifStatus] = useState<"idle" | "loading" | "ready" | "error">("idle");
  const [notifError, setNotifError] = useState("");
  const [openMenu, setOpenMenu] = useState<"notifications" | "account" | null>(null);
  const headerRef = useRef<HTMLElement | null>(null);

  const showLogin = useCallback(() => {
    clearSession();
    setUser(null);
    setOpenMenu(null);
    setNavQuery("");
    setNavOpen(false);
    setFarms([]);
    setSelectedFarmId(null);
    setNotifications([]);
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(showLogin);
    const onEvent = () => showLogin();
    window.addEventListener("ft-unauthorized", onEvent);
    const onHash = () => { setTab(moduleFromHash()); setNavOpen(false); };
    window.addEventListener("hashchange", onHash);
    return () => {
      setUnauthorizedHandler(null);
      window.removeEventListener("ft-unauthorized", onEvent);
      window.removeEventListener("hashchange", onHash);
    };
  }, [showLogin]);

  useEffect(() => {
    if (!getAccessToken()) { setBooting(false); return; }
    api.me()
      .then((profile) => {
        setUser(profile);
        if (!hasPermission(profile, ITEM_BY_ID.get(moduleFromHash())?.permission ?? "dashboard:view")) {
          const first = accessibleSections(profile)[0]?.items[0]?.id ?? "FM03";
          setTab(first);
          window.location.hash = first;
        }
      })
      .catch(() => showLogin())
      .finally(() => setBooting(false));
  }, [showLogin]);

  const loadFarms = useCallback(async (selectLatest = false) => {
    setFarmStatus("loading");
    setFarmError("");
    try {
      const res = await api.twinFarms();
      const items = res.items ?? [];
      setFarms(items);
      const latest = [...items].sort((a, b) =>
        String(b.updated_at ?? "").localeCompare(String(a.updated_at ?? "")))[0]?.farm_id ?? null;
      setSelectedFarmId((cur) => selectLatest
        ? latest
        : (cur && items.some((f) => f.farm_id === cur) ? cur : (items[0]?.farm_id ?? null)));
      setFarmStatus("ready");
    } catch (err) {
      setFarmError(err instanceof Error ? err.message : "Could not load farms");
      setFarmStatus("error");
    }
  }, []);

  const loadNotifications = useCallback(async () => {
    setNotifStatus("loading");
    setNotifError("");
    try {
      const res = await api.notifications();
      setNotifications(res.items ?? []);
      setNotifStatus("ready");
    } catch (err) {
      setNotifError(err instanceof Error ? err.message : "Could not load notifications");
      setNotifStatus("error");
    }
  }, []);

  useEffect(() => {
    if (!user || !hasPermission(user, "dashboard:view")) return;
    void loadFarms();
    void loadNotifications();
  }, [user, loadFarms, loadNotifications]);

  useEffect(() => {
    if (!openMenu) return;
    const onDocClick = (e: MouseEvent) => {
      if (headerRef.current && !headerRef.current.contains(e.target as Node)) setOpenMenu(null);
    };
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") { setOpenMenu(null); setNavOpen(false); } };
    document.addEventListener("mousedown", onDocClick);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDocClick);
      document.removeEventListener("keydown", onKey);
    };
  }, [openMenu, navOpen]);

  const sections = useMemo(() => (user ? accessibleSections(user) : []), [user]);
  const visibleSections = useMemo(() => {
    const q = navQuery.trim().toLowerCase();
    if (!q) return sections;
    return sections
      .map((s) => ({ ...s, items: s.items.filter((i) =>
        `${s.label} ${i.label} ${i.code}`.toLowerCase().includes(q)) }))
      .filter((s) => s.items.length > 0);
  }, [sections, navQuery]);
  const activeItem = ITEM_BY_ID.get(tab);
  const activeSection = SECTION_BY_ID.get(tab);
  const canViewActive = !!(user && activeItem && hasPermission(user, activeItem.permission));
  const unreadCount = notifications.filter((n) => !n.is_read && !n.read && n.status !== "read").length;

  function navigate(next: ModuleId) {
    setTab(next);
    window.location.hash = next;
    window.scrollTo({ top: 0, behavior: "instant" });
    setNavOpen(false);
    setOpenMenu(null);
    setNavQuery("");
    const section = SECTION_BY_ID.get(next);
    if (section && section.items.length > 1) {
      setExpanded((prev) => prev.includes(section.key) ? prev : [...prev, section.key]);
    }
  }

  function toggleSection(section: NavSection) {
    if (section.items.length === 1) {
      navigate(section.items[0].id);
      return;
    }
    setExpanded((prev) => prev.includes(section.key)
      ? prev.filter((k) => k !== section.key)
      : [...prev, section.key]);
  }

  async function markRead(id: number | string) {
    try {
      await api.markNotificationRead(id);
      setNotifications((prev) => prev.map((n) =>
        String(n.notification_id ?? n.id) === String(id) ? { ...n, is_read: true, read: true, status: "read" } : n));
    } catch (err) {
      setNotifError(err instanceof Error ? err.message : "Could not mark notification as read");
    }
  }

  async function logout() {
    try { await api.logout(); } catch { /* clear local session regardless */ }
    showLogin();
  }

  if (booting) {
    return <div className="boot-screen"><Loading label="Connecting to FarmTwin…" /></div>;
  }
  if (!user) {
    return <Login onSuccess={setUser} />;
  }

  const goSetup = () => navigate("SETUP");
  const selectedFarm = farms.find((f) => f.farm_id === selectedFarmId) ?? null;

  const bottomDestinations = ([
    { id: "FM03", label: "Overview", icon: "◫", permission: "dashboard:view" },
    { id: hasPermission(user, "locations:manage") ? "SETUP" : "FM07", label: "Farm Map", icon: "🧭", permission: "dashboard:view" },
    { id: "FM11", label: "Twin", icon: "◈", permission: "dashboard:view" },
    { id: "FM13", label: "Alerts", icon: "🔔", permission: "dashboard:view" },
  ] as Array<{ id: ModuleId; label: string; icon: string; permission: string }>).filter((d) => hasPermission(user, d.permission));

  return (
    <div className="app-shell">
      <header className="topbar" ref={headerRef}>
        <button type="button" className="menu-toggle" aria-label="Toggle navigation" aria-expanded={navOpen}
          onClick={() => setNavOpen(!navOpen)}>☰</button>
        <div className="brand compact" onClick={() => navigate("FM03")} role="button" tabIndex={0}
          onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && navigate("FM03")}>
          <span className="brand-icon" aria-hidden="true">🌱</span>
          <span className="brand-text">FarmTwin <small>Smart Agriculture</small></span>
        </div>
        <nav className="breadcrumbs" aria-label="Breadcrumb">
          <span className="crumb-root">Workspace</span>
          <span className="crumb-sep" aria-hidden="true">/</span>
          <span>{activeSection?.label ?? "Workspace"}</span>
          {activeSection && activeSection.items.length > 1 && activeItem && (
            <>
              <span className="crumb-sep" aria-hidden="true">/</span>
              <strong>{activeItem.label}</strong>
            </>
          )}
        </nav>
        <div className="header-tools">
          <div className="header-search">
            <span className="header-search-icon" aria-hidden="true">⌕</span>
            <input type="search" value={navQuery} onChange={(e) => setNavQuery(e.target.value)}
              aria-label="Search modules" placeholder="Search modules…" />
          </div>
          <div className="farm-picker" title="Farm context from registered digital-twin boundaries">
            <span className="farm-picker-label">Farm</span>
            {farmStatus === "loading" ? (
              <span className="farm-picker-loading"><span className="spinner small-spinner" aria-hidden="true" /> Loading…</span>
            ) : farmStatus === "error" ? (
              <button type="button" className="link-btn" onClick={() => void loadFarms()} title={farmError}>Retry farms</button>
            ) : (
              <select className="farm-select" aria-label="Active farm" value={selectedFarmId ?? ""}
                onChange={(e) => setSelectedFarmId(e.target.value ? Number(e.target.value) : null)}>
                {farms.length === 0
                  ? <option value="">No registered farm</option>
                  : farms.map((f) => <option key={f.farm_id} value={f.farm_id}>{f.farm_name}</option>)}
              </select>
            )}
          </div>

          <div className="popover-anchor">
            <button type="button" className={`icon-btn bell-btn ${openMenu === "notifications" ? "is-open" : ""}`}
              aria-label={`Notifications (${unreadCount} unread)`} aria-expanded={openMenu === "notifications"}
              onClick={() => setOpenMenu(openMenu === "notifications" ? null : "notifications")}>
              🔔{unreadCount > 0 && <span className="count-badge">{unreadCount > 99 ? "99+" : unreadCount}</span>}
            </button>
            {openMenu === "notifications" && (
              <div className="popover notifications-popover" role="dialog" aria-label="Notifications">
                <div className="popover-head">
                  <strong>Notifications</strong>
                  <button type="button" className="link-btn" onClick={() => void loadNotifications()}>Refresh</button>
                </div>
                {notifStatus === "loading" && <Loading label="Loading notifications…" />}
                {notifStatus === "error" && <ErrorBanner message={notifError} onRetry={() => void loadNotifications()} />}
                {notifStatus === "ready" && notifications.length === 0 && (
                  <EmptyState icon="🔕" title="No notifications" message="No notifications have been recorded by the backend." />
                )}
                {notifications.length > 0 && (
                  <ul className="notification-list">
                    {notifications.slice(0, 12).map((n, idx) => {
                      const id = String(n.notification_id ?? n.id ?? idx);
                      const read = !!(n.is_read || n.read || n.status === "read");
                      return (
                        <li key={id} className={read ? "is-read" : ""}>
                          <div>
                            <div className="notif-title">{String(n.title ?? n.message ?? n.description ?? "Notification")}</div>
                            <small className="muted">{fmtAgo(String(n.created_at ?? n.sent_at ?? ""))}</small>
                          </div>
                          {!read && <button type="button" className="link-btn" onClick={() => void markRead(id)}>Mark read</button>}
                        </li>
                      );
                    })}
                  </ul>
                )}
                {hasPermission(user, "dashboard:view") && (
                  <div className="popover-foot">
                    <button type="button" className="link-btn" onClick={() => navigate("FM13")}>Open alerts &amp; notifications →</button>
                  </div>
                )}
              </div>
            )}
          </div>

          <div className="popover-anchor">
            <button type="button" className={`account-btn ${openMenu === "account" ? "is-open" : ""}`}
              aria-label="Account menu" aria-expanded={openMenu === "account"}
              onClick={() => setOpenMenu(openMenu === "account" ? null : "account")}>
              <span className="avatar" aria-hidden="true">{initials(user.full_name || user.username)}</span>
              <span className="user-chip"><b>{user.username}</b> <small>{pretty(user.role)}</small></span>
              <span aria-hidden="true">▾</span>
            </button>
            {openMenu === "account" && (
              <div className="popover account-popover" role="dialog" aria-label="Account menu">
                <div className="account-summary">
                  <strong>{user.full_name || user.username}</strong>
                  <small className="muted">{user.email || "No email on file"}</small>
                  <small className="muted">Role: {pretty(user.role)} · MFA: {user.mfa_enabled ? "Enabled" : "Disabled"}</small>
                </div>
                {selectedFarm && <div className="account-farm muted small">Farm context: <b>{selectedFarm.farm_name}</b></div>}
                {hasPermission(user, "users:read") && (
                  <button type="button" className="popover-action" onClick={() => navigate("FM01")}>Manage users &amp; roles</button>
                )}
                <button type="button" className="popover-action danger" onClick={() => void logout()}>Sign out</button>
              </div>
            )}
          </div>
        </div>
      </header>

      <div className="body-layout">
        <aside className={`sidebar ${navOpen ? "open" : ""}`} aria-label="Modules">
          <button type="button" className="sidebar-close" aria-label="Close navigation"
            onClick={() => setNavOpen(false)}>×</button>
          <div className="drawer-search">
            <span className="drawer-search-icon" aria-hidden="true">⌕</span>
            <input type="search" value={navQuery} onChange={(e) => setNavQuery(e.target.value)}
              aria-label="Search modules in drawer" placeholder="Search modules…" />
          </div>
          <div className="mobile-farm-context">
            <label className="field">
              <span>Active farm</span>
              {farmStatus === "loading" ? (
                <span className="farm-picker-loading"><span className="spinner small-spinner" aria-hidden="true" /> Loading…</span>
              ) : farmStatus === "error" ? (
                <button type="button" className="link-btn" onClick={() => void loadFarms()} title={farmError}>Retry farms</button>
              ) : (
                <select aria-label="Active farm (mobile)" value={selectedFarmId ?? ""}
                  onChange={(e) => setSelectedFarmId(e.target.value ? Number(e.target.value) : null)}>
                  {farms.length === 0
                    ? <option value="">No registered farm</option>
                    : farms.map((f) => <option key={f.farm_id} value={f.farm_id}>{f.farm_name}</option>)}
                </select>
              )}
            </label>
          </div>
          <div className="sidebar-caption">{navQuery.trim() ? "MATCHING MODULES" : "PLATFORM NAVIGATION"}</div>
          {visibleSections.length === 0 && <div className="sidebar-empty">No accessible modules match “{navQuery.trim()}”.</div>}
          {visibleSections.map((section) => {
            const isActiveSection = activeSection?.key === section.key;
            const isExpanded = !!navQuery.trim() || expanded.includes(section.key) || isActiveSection;
            return (
              <div key={section.key} className="nav-section" data-key={section.key}>
                <button type="button"
                  className={`nav-section-btn ${isActiveSection ? "active" : ""}`}
                  aria-expanded={(section.items.length > 1 || !!navQuery.trim()) ? isExpanded : undefined}
                  onClick={() => toggleSection(section)}>
                  <span className="nav-icon" aria-hidden="true">{section.icon}</span>
                  <span className="nav-title">{section.label}</span>
                  {(section.items.length > 1 || !!navQuery.trim())
                    ? <span className="nav-chevron" aria-hidden="true">{isExpanded ? "▾" : "▸"}</span>
                    : null}
                </button>
                {(section.items.length > 1 || !!navQuery.trim()) && isExpanded && (
                  <div className="nav-submenu">
                    {section.items.map((item) => (
                      <button key={item.id} type="button"
                        className={`nav-subitem ${tab === item.id ? "active" : ""}`}
                        onClick={() => navigate(item.id)}>
                        <span aria-hidden="true">{item.icon}</span>
                        <span className="nav-title">{item.label}</span>
                      </button>
                    ))}
                  </div>
                )}
              </div>
            );
          })}
        </aside>
        {navOpen && <button type="button" className="sidebar-backdrop" aria-label="Close navigation" onClick={() => setNavOpen(false)} />}
        <main className="main-content">
          {!canViewActive ? (
            <div className="card permission-denied">
              <EmptyState
                icon="🔒"
                title="Permission required"
                message={`Your role (${pretty(user.role)}) does not have the ${activeItem?.permission ?? "required"} permission needed to open ${activeItem?.label ?? "this module"}.`}
                action={sections[0]?.items[0]
                  ? <button type="button" className="btn primary" onClick={() => navigate(sections[0].items[0].id)}>Go to {sections[0].items[0].label}</button>
                  : undefined}
              />
            </div>
          ) : (
            <>
              {tab === "FM01" && <FM01_AuthUsers user={user} onUserUpdate={setUser} />}
              {tab === "FM02" && <FM02_RobotsDevices onGoSetup={goSetup} />}
              {tab === "FM03" && <Dashboard onGoSetup={goSetup} onGoTwin={() => navigate("FM11")} />}
              {tab === "FM04" && <FM04_Soil />}
              {tab === "FM05" && <FM05_Environment />}
              {tab === "FM06" && <FM06_Movement />}
              {tab === "FM07" && <FM07_GpsMapping onGoSetup={goSetup} />}
              {tab === "FM08" && <FM08_Irrigation />}
              {tab === "FM09" && <FM09_Water />}
              {tab === "FM10" && <FM10_Power />}
              {tab === "FM11" && <TwinView onGoSetup={goSetup} onGoOperations={() => navigate("FM08")} code="FM11" globalFarmId={selectedFarmId} />}
              {tab === "FM12" && <FM12_Iot />}
              {tab === "FM13" && <FM13_Alerts />}
              {tab === "FM14" && <FM14_Analytics />}
              {tab === "FM15" && <FM15_Reports />}
              {tab === "FM16" && <FM16_Settings />}
              {tab === "FM17" && <FM17_Safety onGoMovement={() => navigate("FM06")} />}
              {tab === "FM18" && <FM18_Integration />}
              {tab === "FM19" && <AiModuleView config={AI_MODULE_CONFIGS.FM19} />}
              {tab === "FM20" && <AiModuleView config={AI_MODULE_CONFIGS.FM20} />}
              {tab === "FM21" && <AiModuleView config={AI_MODULE_CONFIGS.FM21} />}
              {tab === "FM22" && <AiModuleView config={AI_MODULE_CONFIGS.FM22} />}
              {tab === "SETUP" && <SetupView onGoTwin={() => navigate("FM11")}
                onBoundarySaved={() => void loadFarms(true)} />}
            </>
          )}
        </main>
      </div>
      <nav className="bottom-nav" aria-label="Primary destinations">
        {bottomDestinations.map((d) => (
          <button key={d.id} type="button" data-key={d.id === "SETUP" ? "setup" : d.id.toLowerCase()}
            className={`bottom-nav-item ${tab === d.id ? "active" : ""}`}
            aria-current={tab === d.id ? "page" : undefined}
            onClick={() => navigate(d.id)}>
            <span aria-hidden="true">{d.icon}</span>
            <span>{d.label}</span>
          </button>
        ))}
        <button type="button" data-key="more" className={`bottom-nav-item ${navOpen ? "active" : ""}`}
          aria-expanded={navOpen} onClick={() => setNavOpen(!navOpen)}>
          <span aria-hidden="true">☰</span>
          <span>More</span>
        </button>
      </nav>
      <footer className="footer">
        <span>FarmTwin · Smart Farm Digital Twin · Real farm data only</span>
      </footer>
    </div>
  );
}
