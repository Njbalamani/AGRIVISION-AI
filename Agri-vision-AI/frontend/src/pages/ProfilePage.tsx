import { BadgeCheck, KeyRound, Mail, MapPin, Phone, Shield, UserRound } from "lucide-react";
import { useState } from "react";
import type { FormEvent } from "react";

import { ErrorBanner } from "../components/ErrorBanner";
import { PageHeader } from "../components/PageHeader";
import { Spinner } from "../components/LoadingScreen";
import { StatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { api, getErrorMessage } from "../lib/api";
import { formatDateTime, initials } from "../lib/format";
import type { User } from "../types/api";

export function ProfilePage() {
  const { user, updateUser } = useAuth();
  const [form, setForm] = useState({
    first_name: user?.first_name || "",
    last_name: user?.last_name || "",
    email: user?.email || "",
    phone: user?.phone || "",
    address: user?.address || "",
    district: user?.district || "",
    state: user?.state || "",
    country: user?.country || "India",
    postal_code: user?.postal_code || "",
  });
  const [saving, setSaving] = useState(false);
  const [resetting, setResetting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [resetMessage, setResetMessage] = useState("");

  if (!user) return null;

  const update = (field: keyof typeof form, value: string) => {
    setForm((current) => ({ ...current, [field]: value }));
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setError("");
    setSuccess("");
    try {
      const response = await api.patch<User>("/auth/profile/", form);
      updateUser(response.data);
      setSuccess("Profile updated.");
    } catch (submitError) {
      setError(getErrorMessage(submitError));
    } finally {
      setSaving(false);
    }
  };

  const requestPasswordReset = async () => {
    setResetting(true);
    setError("");
    setResetMessage("");
    try {
      await api.post("/auth/password-reset/", { email: user.email });
      setResetMessage("If this account exists, reset instructions have been sent to the registered email.");
    } catch (resetError) {
      setError(getErrorMessage(resetError));
    } finally {
      setResetting(false);
    }
  };

  return (
    <div className="page-stack">
      <PageHeader title="My profile" subtitle="Keep contact and location details current for field-specific recommendations." />
      <ErrorBanner message={error} onDismiss={() => setError("")} />
      {success ? <div className="success-banner">{success}</div> : null}

      <section className="profile-hero panel">
        <span className="profile-avatar">{initials(user.display_name || user.username)}</span>
        <div>
          <h2>{user.display_name}</h2>
          <p>@{user.username} · {user.email}</p>
          <div className="profile-badges">
            <StatusBadge value={user.role_display} tone="blue" />
            <StatusBadge value={user.is_verified ? "Verified" : "Unverified"} tone={user.is_verified ? "green" : "amber"} />
          </div>
        </div>
        <div className="profile-meta">
          <div><span>Joined</span><strong>{formatDateTime(user.date_joined)}</strong></div>
          <div><span>Last login</span><strong>{formatDateTime(user.last_login)}</strong></div>
        </div>
      </section>

      <section className="workspace-grid">
        <form className="panel form-panel" onSubmit={submit}>
          <div className="panel-header">
            <div>
              <p className="eyebrow">Personal details</p>
              <h2>Contact information</h2>
            </div>
            <UserRound size={19} className="panel-icon" />
          </div>
          <div className="form-grid">
            <label className="field"><span>First name</span><input value={form.first_name} onChange={(event) => update("first_name", event.target.value)} /></label>
            <label className="field"><span>Last name</span><input value={form.last_name} onChange={(event) => update("last_name", event.target.value)} /></label>
          </div>
          <label className="field"><span><Mail size={14} /> Email</span><input type="email" value={form.email} onChange={(event) => update("email", event.target.value)} required /></label>
          <label className="field"><span><Phone size={14} /> Phone</span><input value={form.phone} onChange={(event) => update("phone", event.target.value)} /></label>
          <label className="field"><span><MapPin size={14} /> Address</span><input value={form.address} onChange={(event) => update("address", event.target.value)} /></label>
          <div className="form-grid form-grid-three">
            <label className="field"><span>District</span><input value={form.district} onChange={(event) => update("district", event.target.value)} /></label>
            <label className="field"><span>State</span><input value={form.state} onChange={(event) => update("state", event.target.value)} /></label>
            <label className="field"><span>Postal code</span><input value={form.postal_code} onChange={(event) => update("postal_code", event.target.value)} /></label>
          </div>
          <label className="field"><span>Country</span><input value={form.country} onChange={(event) => update("country", event.target.value)} /></label>
          <button type="submit" className="button button-primary button-block" disabled={saving}>
            {saving ? <Spinner label="Saving" /> : "Save profile"}
          </button>
        </form>

        <div className="result-column">
          <article className="panel">
            <div className="panel-header">
              <div>
                <p className="eyebrow">Account</p>
                <h2>Access and security</h2>
              </div>
              <Shield size={19} className="panel-icon" />
            </div>
            <div className="factor-list">
              <div><span>Role</span><strong>{user.role_display}</strong></div>
              <div><span>Account status</span><strong>{user.is_active === false ? "Inactive" : "Active"}</strong></div>
              <div><span>Verification</span><strong>{user.is_verified ? "Verified" : "Pending"}</strong></div>
            </div>
            <div className="result-copy">
              <h3>Password</h3>
              <p>Send a password-reset link to the email address on this account.</p>
            </div>
            <button type="button" className="button button-secondary button-block" onClick={requestPasswordReset} disabled={resetting}>
              {resetting ? <Spinner label="Sending" /> : <><KeyRound size={16} /> Request password reset</>}
            </button>
            {resetMessage ? <p className="form-note success-text">{resetMessage}</p> : null}
          </article>

          <article className="panel">
            <div className="panel-header">
              <div>
                <p className="eyebrow">Why this matters</p>
                <h2>Location-aware guidance</h2>
              </div>
              <BadgeCheck size={19} className="panel-icon" />
            </div>
            <p className="muted-copy">
              District, state and contact details help admins support your account and make field records easier to
              review. Farm coordinates and soil observations still drive the actual weather, irrigation and
              model results.
            </p>
          </article>
        </div>
      </section>
    </div>
  );
}
