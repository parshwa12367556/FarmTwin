import { useState, type FormEvent } from "react";
import { api } from "../api";
import type { GenericRecord, UserProfile } from "../types";
import { asArray, fmtTime } from "../utils";
import { ModuleShell } from "../components/ModuleShell";
import { useModuleData } from "../components/hooks";
import { Badge, Card, EmptyState, JsonTable, TextField } from "../components/ui";
import { permissionLabel, permissionOptions } from "../permissionLabels";

export function FM01_AuthUsers({ user, onUserUpdate }: { user: UserProfile; onUserUpdate: (u: UserProfile) => void }) {
  const m = useModuleData({
    users: () => api.users(100),
    roles: () => api.roles(),
    permissions: () => api.permissions(),
    sessions: () => api.sessions(),
  });
  const [tab, setTab] = useState<"users" | "roles" | "security">("users");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("viewer");
  const [adminPw, setAdminPw] = useState("");
  const [roleName, setRoleName] = useState("");
  const [roleDesc, setRoleDesc] = useState("");
  const [selectedRole, setSelectedRole] = useState("");
  const [selectedPerms, setSelectedPerms] = useState<string[]>([]);
  const [curPw, setCurPw] = useState("");
  const [newPw, setNewPw] = useState("");
  const [mfaCode, setMfaCode] = useState("");
  const [enroll, setEnroll] = useState<GenericRecord | null>(null);

  const users = asArray(m.data.users as { items?: GenericRecord[] });
  const roles = asArray(m.data.roles as { items?: GenericRecord[] });
  const permissions = asArray(m.data.permissions as { items?: GenericRecord[] });
  const sessions = asArray(m.data.sessions as GenericRecord[]);

  async function createUser(e: FormEvent) {
    e.preventDefault();
    try {
      await m.run(() => api.createUser({ username, password, email: email || null, full_name: fullName || null, role }), "User created.");
      setUsername(""); setPassword(""); setEmail(""); setFullName("");
    } catch (err) { m.showError(err); }
  }

  async function loadRolePermissions(id: string) {
    setSelectedRole(id);
    if (!id) return;
    try {
      const res = await api.rolePermissions(id);
      setSelectedPerms(asArray((res as GenericRecord).permissions as string[]).map((p) => String(p)).filter(Boolean));
    } catch (err) { m.showError(err); }
  }

  return (
    <ModuleShell title="User & Access Management"
      description="Accounts, roles, permissions, sessions, MFA, and password security — all backed by live endpoints."
      loading={m.loading} success={m.notice} errors={m.errors} onRefresh={() => void m.refresh()}>
      <div className="tabs">
        {(["users", "roles", "security"] as const).map((k) => (
          <button key={k} type="button" className={tab === k ? "active" : ""} onClick={() => setTab(k)}>
            {k === "users" ? "Users" : k === "roles" ? "Roles & permissions" : "My security"}
          </button>
        ))}
      </div>

      {tab === "users" && <div className="ops-grid">
        <Card title="Create user" subtitle="Provision a new user account with an assigned role">
          <form className="form-stack" onSubmit={createUser}>
            <div className="form-row">
              <TextField label="Username" value={username} onChange={setUsername} required hint="3–50 chars: A-Z a-z 0-9 _ . -" />
              <TextField label="Role" value={role} onChange={setRole} required />
            </div>
            <div className="form-row">
              <TextField label="Email" type="email" value={email} onChange={setEmail} />
              <TextField label="Full name" value={fullName} onChange={setFullName} />
            </div>
            <TextField label="Initial password" type="password" value={password} onChange={setPassword} required autoComplete="new-password" />
            <button type="submit" className="btn primary">Create user</button>
          </form>
        </Card>
        <Card title="Registered users" subtitle={`${users.length} accounts`}>
          {users.length === 0 ? <EmptyState icon="users" title="No users" message="No user accounts returned by the backend." /> :
            <div className="entity-list">{users.map((u, i) => (
              <div key={i} className="entity-row">
                <div><b>{String(u.username)}</b> <Badge value={u.status ? String(u.status) : "active"} /> <Badge value={u.role ? String(u.role) : null} />
                  <div className="muted small">{String(u.email ?? "No email")} · MFA {u.mfa_enabled ? "on" : "off"} · last login {fmtTime(String(u.last_login_at ?? ""))}</div>
                </div>
                <div className="row-actions">
                  <button type="button" className="btn ghost small" onClick={async () => {
                    const pw = window.prompt("Current admin password", "");
                    if (pw === null) return;
                    const status = String(u.status) === "active" ? "disabled" : "active";
                    try { await m.run(() => api.updateUserStatus(String(u.id), { status, current_password: pw }), `User ${status}.`); }
                    catch (err) { m.showError(err); }
                  }}>{String(u.status) === "active" ? "Disable" : "Activate"}</button>
                </div>
              </div>
            ))}</div>}
        </Card>
      </div>}

      {tab === "roles" && <div className="ops-grid">
        <Card title="Roles & permissions" subtitle={`${roles.length} roles · ${permissions.length} permissions`}>
          <div className="entity-list">{roles.map((r, i) => (
            <div key={i} className="entity-row">
              <div><b>{String(r.name)}</b> <Badge value={r.is_active === false ? "inactive" : "active"} />
                <div className="muted small">{String(r.description ?? "")} · {asArray(r.permissions as string[]).length} permissions</div>
              </div>
              <button type="button" className="btn ghost small" onClick={() => void loadRolePermissions(String(r.id))}>Edit permissions</button>
            </div>
          ))}</div>
          <h4 className="subhead">Create role</h4>
          <form className="form-stack" onSubmit={async (e) => {
            e.preventDefault();
            try { await m.run(() => api.createRole({ name: roleName, description: roleDesc || null }), "Role created."); setRoleName(""); setRoleDesc(""); }
            catch (err) { m.showError(err); }
          }}>
            <TextField label="Role name" value={roleName} onChange={setRoleName} required />
            <TextField label="Description" value={roleDesc} onChange={setRoleDesc} />
            <button type="submit" className="btn ghost small">Create role</button>
          </form>
        </Card>
        <div className="detail-stack">
          <Card title="Assign access" subtitle={selectedRole ? `Role #${selectedRole}` : "Select a role first"}>
            {!selectedRole ? <EmptyState icon="shield" title="No role selected" message="Choose Edit permissions on a role to manage its access." /> : (
              <form className="form-stack" onSubmit={async (e) => {
                e.preventDefault();
                if (!selectedPerms.length) { m.showError(new Error("Select at least one access capability.")); return; }
                try {
                  await m.run(() => api.setRolePermissions(selectedRole, { permissions: selectedPerms, current_password: adminPw || null }), "Role permissions updated.");
                  setAdminPw("");
                } catch (err) { m.showError(err); }
              }}>
                <div className="perm-checklist" role="group" aria-label="Access capabilities">
                  {permissionOptions(permissions).map(({ id, label }) => (
                    <label key={id} className="perm-option">
                      <input type="checkbox" checked={selectedPerms.includes(id)}
                        onChange={(e) => setSelectedPerms((prev) => e.target.checked ? [...prev, id] : prev.filter((p) => p !== id))} />
                      <span>{label}</span>
                    </label>
                  ))}
                </div>
                <TextField label="Current password (if required)" type="password" value={adminPw} onChange={setAdminPw} autoComplete="current-password" />
                <button type="submit" className="btn primary small">Save access</button>
              </form>
            )}
          </Card>
          <Card title="Available access" subtitle={`${permissions.length} capabilities`}>
            {permissions.length === 0 ? <EmptyState icon="shield" title="No capabilities defined" message="Access capabilities returned by the backend appear here." /> : (
              <ul className="perm-summary-list">
                {permissionOptions(permissions).map(({ id, label }) => (
                  <li key={id}>{label}</li>
                ))}
              </ul>
            )}
          </Card>
          <Card title="Active sessions" subtitle={`${sessions.length} sessions`}>
            <JsonTable rows={sessions} empty="No active sessions." />
          </Card>
        </div>
      </div>}

      {tab === "security" && <div className="ops-grid">
        <Card title="Profile" subtitle="Current authenticated account">
          <div className="kv-compact">
            <div><span className="muted">Username</span><b>{user.username}</b></div>
            <div><span className="muted">Role</span><Badge value={user.role} /></div>
            <div><span className="muted">MFA</span><Badge value={user.mfa_enabled ? "active" : "inactive"} /></div>
            <div><span className="muted">Access</span><b>{user.permissions.length} granted</b></div>
          </div>
          <p className="small muted">{user.permissions.length ? user.permissions.map((p) => permissionLabel(p, permissions)).join(" · ") : "No access capabilities granted"}</p>
          <form className="form-stack subform" onSubmit={async (e) => {
            e.preventDefault();
            try { await m.run(() => api.changePassword(curPw, newPw), "Password changed."); setCurPw(""); setNewPw(""); }
            catch (err) { m.showError(err); }
          }}>
            <h4 className="subhead">Change password</h4>
            <TextField label="Current password" type="password" value={curPw} onChange={setCurPw} required autoComplete="current-password" />
            <TextField label="New password" type="password" value={newPw} onChange={setNewPw} required autoComplete="new-password" />
            <button type="submit" className="btn primary small">Change password</button>
          </form>
        </Card>
        <Card title="MFA & sessions" subtitle="TOTP enrollment and active session revocation">
          {!user.mfa_enabled && !enroll && (
            <button type="button" className="btn ghost" onClick={async () => {
              try { setEnroll(await api.mfaEnroll()); } catch (err) { m.showError(err); }
            }}>Enroll authenticator</button>
          )}
          {enroll && <div className="secret-box">
            <b>Add this secret to your authenticator app</b>
            <code>{String(enroll.secret ?? "")}</code>
            <p className="small muted">{String(enroll.otpauth_uri ?? "")}</p>
            <TextField label="Verification code" value={mfaCode} onChange={setMfaCode} required inputMode="numeric" />
            <button type="button" className="btn primary small" onClick={async () => {
              try {
                await api.mfaVerify(mfaCode);
                setEnroll(null); setMfaCode("");
                onUserUpdate({ ...user, mfa_enabled: true });
                await m.refresh();
              } catch (err) { m.showError(err); }
            }}>Enable MFA</button>
          </div>}
          {user.mfa_enabled && <form className="form-stack" onSubmit={async (e) => {
            e.preventDefault();
            try {
              await m.run(() => api.mfaDisable(curPw, mfaCode), "MFA disabled.");
              onUserUpdate({ ...user, mfa_enabled: false });
            } catch (err) { m.showError(err); }
          }}>
            <TextField label="Current password" type="password" value={curPw} onChange={setCurPw} required autoComplete="current-password" />
            <TextField label="Authenticator code" value={mfaCode} onChange={setMfaCode} required inputMode="numeric" />
            <button type="submit" className="btn danger small">Disable MFA</button>
          </form>}
          <h4 className="subhead">Sessions</h4>
          <JsonTable rows={sessions} empty="No active sessions." />
        </Card>
      </div>}
    </ModuleShell>
  );
}
