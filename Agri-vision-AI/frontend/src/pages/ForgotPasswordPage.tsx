import { ArrowLeft, Mail } from "lucide-react";
import { useState } from "react";
import type { FormEvent } from "react";
import { Link } from "react-router-dom";

import { AuthLayout } from "../components/AuthLayout";
import { ErrorBanner } from "../components/ErrorBanner";
import { Spinner } from "../components/LoadingScreen";
import { api, getErrorMessage } from "../lib/api";

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [debugReset, setDebugReset] = useState<{ uid: string; token: string } | null>(null);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setSubmitting(true);
    setError("");
    setMessage("");
    setDebugReset(null);
    try {
      const response = await api.post<{ detail: string; debug_reset?: { uid: string; token: string } }>(
        "/auth/password-reset/",
        { email, frontend_url: window.location.origin },
      );
      setMessage(response.data.detail);
      if (response.data.debug_reset) setDebugReset(response.data.debug_reset);
    } catch (submitError) {
      setError(getErrorMessage(submitError));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthLayout>
      <div className="auth-form-wrap">
        <p className="eyebrow">Account recovery</p>
        <h2>Reset your password</h2>
        <p className="auth-subtitle">We will send a reset link if the email is registered.</p>

        <ErrorBanner message={error} onDismiss={() => setError("")} />
        {message ? (
          <div className="success-banner">
            <p>{message}</p>
            {debugReset ? (
              <Link
                className="text-link"
                to={`/reset-password?uid=${encodeURIComponent(debugReset.uid)}&token=${encodeURIComponent(debugReset.token)}`}
              >
                Open development reset link
              </Link>
            ) : null}
          </div>
        ) : null}

        <form className="stack-form" onSubmit={submit}>
          <label className="field">
            <span>Email</span>
            <span className="input-with-icon">
              <Mail size={17} />
              <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required />
            </span>
          </label>
          <button type="submit" className="button button-primary button-block" disabled={submitting}>
            {submitting ? <Spinner label="Sending" /> : "Send reset link"}
          </button>
        </form>

        <p className="auth-switch">
          <Link to="/login"><ArrowLeft size={14} /> Back to sign in</Link>
        </p>
      </div>
    </AuthLayout>
  );
}
