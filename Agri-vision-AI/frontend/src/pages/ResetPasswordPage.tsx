import { KeyRound } from "lucide-react";
import { useState } from "react";
import type { FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { AuthLayout } from "../components/AuthLayout";
import { ErrorBanner } from "../components/ErrorBanner";
import { Spinner } from "../components/LoadingScreen";
import { api, getErrorMessage } from "../lib/api";

export function ResetPasswordPage() {
  const [params] = useSearchParams();
  const uid = params.get("uid") || "";
  const token = params.get("token") || "";
  const [form, setForm] = useState({ new_password: "", new_password_confirm: "" });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError("");
    if (form.new_password !== form.new_password_confirm) {
      setError("Passwords do not match.");
      return;
    }
    setSubmitting(true);
    try {
      await api.post("/auth/password-reset/confirm/", { uid, token, ...form });
      setSuccess(true);
    } catch (submitError) {
      setError(getErrorMessage(submitError));
    } finally {
      setSubmitting(false);
    }
  };

  if (!uid || !token) {
    return (
      <AuthLayout>
        <div className="auth-form-wrap">
          <p className="eyebrow">Invalid link</p>
          <h2>This reset link is incomplete.</h2>
          <p className="auth-subtitle">Request a new link to continue.</p>
          <Link to="/forgot-password" className="button button-primary button-block">Request a new link</Link>
        </div>
      </AuthLayout>
    );
  }

  return (
    <AuthLayout>
      <div className="auth-form-wrap">
        <p className="eyebrow">Choose a new password</p>
        <h2>Secure your account</h2>
        <p className="auth-subtitle">Use at least eight characters and avoid reused passwords.</p>

        <ErrorBanner message={error} onDismiss={() => setError("")} />
        {success ? (
          <div className="success-banner">
            <p>Your password was updated.</p>
            <Link to="/login" className="text-link">Sign in with the new password</Link>
          </div>
        ) : (
          <form className="stack-form" onSubmit={submit}>
            <label className="field">
              <span>New password</span>
              <span className="input-with-icon">
                <KeyRound size={17} />
                <input
                  type="password"
                  minLength={8}
                  value={form.new_password}
                  onChange={(event) => setForm({ ...form, new_password: event.target.value })}
                  required
                />
              </span>
            </label>
            <label className="field">
              <span>Confirm new password</span>
              <input
                type="password"
                minLength={8}
                value={form.new_password_confirm}
                onChange={(event) => setForm({ ...form, new_password_confirm: event.target.value })}
                required
              />
            </label>
            <button type="submit" className="button button-primary button-block" disabled={submitting}>
              {submitting ? <Spinner label="Updating" /> : "Update password"}
            </button>
          </form>
        )}

        <p className="auth-switch"><Link to="/login">Back to sign in</Link></p>
      </div>
    </AuthLayout>
  );
}
