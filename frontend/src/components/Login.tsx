import { useState, type FormEvent } from "react";
import { api, ApiError, setSession } from "../api";
import type { UserProfile } from "../types";
import { StatusMessage, TextField } from "./ui";
import { Icon } from "./icons";

export function Login({ onSuccess }: { onSuccess: (user: UserProfile) => void }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [mfaCode, setMfaCode] = useState("");
  const [mfaNeeded, setMfaNeeded] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [mode, setMode] = useState<"login" | "forgot" | "reset">("login");
  const [resetToken, setResetToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [notice, setNotice] = useState("");

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const res = await api.login(username, password, mfaNeeded ? mfaCode : undefined);
      setSession(res.access_token, res.refresh_token);
      onSuccess(res.user);
    } catch (err) {
      if (err instanceof ApiError && err.code === "mfa_required") {
        setMfaNeeded(true);
        setError("Enter your authenticator code to complete sign-in.");
      } else {
        setError(err instanceof Error ? err.message : "Login failed");
      }
    } finally {
      setBusy(false);
    }
  }

  async function handleForgot(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const res = await api.forgotPassword(username);
      if (res.reset_token) {
        setResetToken(res.reset_token);
        setMode("reset");
        setNotice("Reset token issued by the backend. Set a new password below.");
      } else {
        setNotice(res.message + " Email/SMS token delivery is not configured; contact an administrator for the reset token.");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Password reset request failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleReset(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const res = await api.resetPassword(resetToken, newPassword);
      setMode("login");
      setResetToken("");
      setNewPassword("");
      setNotice(typeof res.message === "string" && res.message ? res.message : "Password reset complete. Sign in with your new password.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Password reset failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login-view">
      <div className="login-card">
        <div className="brand">
          <span className="brand-icon" aria-hidden="true"><Icon name="leaf" size={26} /></span>
          <span className="brand-text">FarmTwin <small>Smart Agriculture Platform</small></span>
        </div>
        <h2>{mode === "login" ? "Sign in" : mode === "forgot" ? "Reset password" : "Choose a new password"}</h2>
        <p className="muted small">
          {mode === "login"
            ? "Sign in with your FarmTwin account to view your workspace and registered farm data."
            : "Request a password reset link or token using your registered username."}
        </p>

        {mode === "login" && (
          <form onSubmit={handleSubmit}>
            <TextField label="Username" value={username} onChange={setUsername}
              placeholder="Enter username" autoComplete="username" required />
            <div className="password-field">
              <TextField label="Password" value={password} onChange={setPassword}
                type={showPassword ? "text" : "password"} placeholder="Enter password"
                autoComplete="current-password" required />
              <button type="button" className="link-btn small" onClick={() => setShowPassword(!showPassword)}>
                {showPassword ? "Hide" : "Show"}
              </button>
            </div>
            {mfaNeeded && (
              <TextField label="Authenticator code" value={mfaCode} onChange={setMfaCode}
                placeholder="6-digit code" inputMode="numeric" autoComplete="one-time-code" required />
            )}
            <div className="login-links">
              <button type="button" className="link-btn small" onClick={() => { setMode("forgot"); setError(""); setNotice(""); }}>
                Forgot password?
              </button>
            </div>
            <StatusMessage kind="error" text={error} />
            <StatusMessage kind="success" text={notice} />
            <button type="submit" className="btn primary full" disabled={busy}>
              {busy ? "Signing in…" : mfaNeeded ? "Verify & Sign in" : "Login"}
            </button>
          </form>
        )}

        {mode === "forgot" && (
          <form onSubmit={handleForgot}>
            <TextField label="Username" value={username} onChange={setUsername}
              placeholder="Enter your username" autoComplete="username" required />
            <StatusMessage kind="error" text={error} />
            <StatusMessage kind="success" text={notice} />
            <div className="form-row">
              <button type="submit" className="btn primary" disabled={busy}>Request reset</button>
              <button type="button" className="btn ghost" onClick={() => { setMode("login"); setError(""); setNotice(""); }}>Back to sign in</button>
            </div>
          </form>
        )}

        {mode === "reset" && (
          <form onSubmit={handleReset}>
            <TextField label="Reset token" value={resetToken} onChange={setResetToken} required />
            <TextField label="New password" value={newPassword} onChange={setNewPassword}
              type={showPassword ? "text" : "password"} autoComplete="new-password" required
              hint="Minimum 12 characters; enforced by backend policy." />
            <button type="button" className="link-btn small" onClick={() => setShowPassword(!showPassword)}>
              {showPassword ? "Hide password" : "Show password"}
            </button>
            <StatusMessage kind="error" text={error} />
            <StatusMessage kind="success" text={notice} />
            <div className="form-row">
              <button type="submit" className="btn primary" disabled={busy}>Reset password</button>
              <button type="button" className="btn ghost" onClick={() => { setMode("login"); setError(""); setNotice(""); }}>Cancel</button>
            </div>
          </form>
        )}
        <p className="hint">Accounts are created by an administrator in User &amp; Access Management. No default credentials exist.</p>
      </div>
    </div>
  );
}
