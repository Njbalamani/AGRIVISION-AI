import { ArrowRight, LockKeyhole, UserRound } from "lucide-react";
import { useState } from "react";
import type { FormEvent } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";

import { AuthLayout } from "../components/AuthLayout";
import { ErrorBanner } from "../components/ErrorBanner";
import { Spinner } from "../components/LoadingScreen";
import { useAuth } from "../context/AuthContext";
import { getErrorMessage } from "../lib/api";

export function LoginPage() {
  const { login, isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ username: "farmer", password: "AgriVision123!" });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (isAuthenticated) return <Navigate to="/" replace />;

  const target = (location.state as { from?: string } | null)?.from || "/";

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(form);
      navigate(target, { replace: true });
    } catch (loginError) {
      setError(getErrorMessage(loginError));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthLayout>
      <div className="auth-form-wrap">
        <p className="eyebrow">Welcome back</p>
        <h2>Sign in to your workspace</h2>
        <p className="auth-subtitle">Use your AgriVision account to continue.</p>

        <ErrorBanner message={error} onDismiss={() => setError("")} />

        <form onSubmit={handleSubmit} className="stack-form">
          <label className="field">
            <span>Username</span>
            <span className="input-with-icon">
              <UserRound size={17} />
              <input
                value={form.username}
                onChange={(event) => setForm({ ...form, username: event.target.value })}
                autoComplete="username"
                required
              />
            </span>
          </label>
          <label className="field">
            <span>Password</span>
            <span className="input-with-icon">
              <LockKeyhole size={17} />
              <input
                type="password"
                value={form.password}
                onChange={(event) => setForm({ ...form, password: event.target.value })}
                autoComplete="current-password"
                required
              />
            </span>
          </label>
          <button type="submit" className="button button-primary button-block" disabled={submitting}>
            {submitting ? <Spinner label="Signing in" /> : <>Sign in <ArrowRight size={17} /></>}
          </button>
        </form>

        <div className="demo-credentials">
          <strong>Demo access</strong>
          <button
            type="button"
            onClick={() => setForm({ username: "farmer", password: "AgriVision123!" })}
          >
            farmer / AgriVision123!
          </button>
          <button
            type="button"
            onClick={() => setForm({ username: "superadmin", password: "AgriVision123!" })}
          >
            superadmin / AgriVision123!
          </button>
        </div>

        <p className="auth-switch">
          New here? <Link to="/register">Create an account</Link>
        </p>
      </div>
    </AuthLayout>
  );
}

