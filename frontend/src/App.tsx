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

/** Exactly 12 top-level sidebar sections covering all FM01–FM22 views plus real-data setup. */
const NAV_SECTIONS: NavSection[] = [
  {
    key: "overview", label: "Overview", icon: "◫",
    items: [{ id: "FM03", label: "Main Dashboard", icon: "◫", permission: "dashboard:view", code: "FM03" }],
  },
  {
    key: "farm-management", label: "Farm Management", icon: "🌾",
    items: [
      { id: "SETUP", label: "Add Farm GPS Boundary", icon: "🧭", permission: "locations:manage", code: "DATA" },
      { id: "FM07", label: "GPS & Mapping", icon: "🗺️", permission: "dashboard:view", code: "FM07" },
    ],
  },
  {
    key: "robot-management", label: "Robot Management", icon: "🤖",
    items: [
      { id: "FM02", label: "Robots & Devices", icon: "🤖", permission: "dashboard:view", code: "FM02" },
      { id: "FM12", label: "IoT & Communication", icon: "📡", permission: "dashboard:view", code: "FM12" },
    ],
  },
  {
    key: "monitoring", label: "Monitoring", icon: "🌱",
    items: [
      { id: "FM04", label: "Soil Monitoring", icon: "💧", permission: "dashboard:view", code: "FM04" },
      { id: "FM05", label: "Environment", icon: "🌤️", permission: "dashboard:view", code: "FM05" },
    ],
  },
  {
    key: "operations", label: "Operations", icon: "🕹️",
    items: [
      { id: "FM06", label: "Movement & Control", icon: "🕹️", permission: "dashboard:view", code: "FM06" },
      { id: "FM08", label: "Smart Irrigation", icon: "🚿", permission: "dashboard:view", code: "FM08" },
      { id: "FM09", label: "Water & Flow", icon: "🛢️", permission: "dashboard:view", code: "FM09" },
      { id: "FM10", label: "Battery & Solar", icon: "🔋", permission: "dashboard:view", code: "FM10" },
    ],
  },
  {
    key: "digital-twin", label: "Digital Twin", icon: "◈",
    items: [{ id: "FM11", label: "3D Digital Twin", icon: "◈", permission: "dashboard:view", code: "FM11" }],
  },
  {
    key: "analytics", label: "Analytics", icon: "📈",
    items: [{ id: "FM14", label: "History & Analytics", icon: "📈", permission: "history:view", code: "FM14" }],
  },
  {
    key: "reports", label: "Reports", icon: "📄",
    items: [{ id: "FM15", label: "Reports & Export", icon: "📄", permission: "history:view", code: "FM15" }],
  },
  {
    key: "ai-advisory", label: "AI & Advisory", icon: "🌿",
    items: [
      { id: "FM19", label: "Crop & Disease AI", icon: "🌿", permission: "advisory:view", code: "FM19" },
      { id: "FM20", label: "Pest & Risk AI", icon: "🐛", permission: "advisory:view", code: "FM20" },
      { id: "FM21", label: "Nutrient & Fertilizer AI", icon: "🧪", permission: "advisory:view", code: "FM21" },
      { id: "FM22", label: "Crop Protection Advisory", icon: "📋", permission: "advisory:view", code: "FM22" },
    ],
  },
  {
    key: "notifications", label: "Notifications", icon: "🔔",
    items: [
      { id: "FM13", label: "Alerts & Notifications", icon: "🔔", permission: "dashboard:view", code: "FM13" },
      { id: "FM17", label: "Safety & Faults", icon: "⚠️", permission: "dashboard:view", code: "FM17" },
    ],
  },
  {
    key: "settings", label: "Settings", icon: "⚙️",
    items: [{ id: "FM16", label: "Settings", icon: "⚙️", permission: "settings:manage", code: "FM16" }],
  },
  {
    key: "administration", label: "Administration", icon: "👤",
    items: [
      { id: "FM01", label: "Auth & Users", icon: "👤", permission: "users:read", code: "FM01" },
      { id: "FM18", label: "Testing & Integration", icon: "🔌", permission: "dashboard:view", code: "FM18" },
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
                    : <small className="nav-code">{section.items[0].code}</small>}
                </button>
                {(section.items.length > 1 || !!navQuery.trim()) && isExpanded && (
                  <div className="nav-submenu">
                    {section.items.map((item) => (
                      <button key={item.id} type="button"
                        className={`nav-subitem ${tab === item.id ? "active" : ""}`}
                        onClick={() => navigate(item.id)}>
                        <span aria-hidden="true">{item.icon}</span>
                        <span className="nav-title">{item.label}</span>
                        <small className="nav-code">{item.code}</small>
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
      <footer className="footer">
        <span>FarmTwin v0.7.0 · FM01–FM22 · Real backend data only · Interim SSE (M12 MQTT pending)</span>
      </footer>
    </div>
  );
}
