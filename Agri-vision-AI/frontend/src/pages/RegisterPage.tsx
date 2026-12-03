import { ArrowRight } from "lucide-react";
import { useState } from "react";
import type { FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";

import { AuthLayout } from "../components/AuthLayout";
import { ErrorBanner } from "../components/ErrorBanner";
import { Spinner } from "../components/LoadingScreen";
import { useAuth } from "../context/AuthContext";
import { getErrorMessage } from "../lib/api";

export function RegisterPage() {
  const { register, isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    first_name: "",
    last_name: "",
    username: "",
    email: "",
    password: "",
    password_confirm: "",
    role: "FARMER" as "FARMER" | "RESEARCHER",
    phone: "",
    district: "",
    state: "",
  });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (isAuthenticated) return <Navigate to="/" replace />;

  const update = (field: keyof typeof form, value: string) => {
    setForm((current) => ({ ...current, [field]: value }));
  };

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError("");
    if (form.password !== form.password_confirm) {
      setError("Passwords do not match.");
      return;
    }
    setSubmitting(true);
    try {
      await register(form);
      navigate("/", { replace: true });
    } catch (registerError) {
      setError(getErrorMessage(registerError));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthLayout>
      <div className="auth-form-wrap auth-form-wide">
        <p className="eyebrow">Create account</p>
        <h2>Start a field workspace</h2>
        <p className="auth-subtitle">Farmers and researchers can register directly.</p>

        <ErrorBanner message={error} onDismiss={() => setError("")} />

        <form onSubmit={handleSubmit} className="stack-form">
          <div className="form-grid">
            <label className="field">
              <span>First name</span>
              <input value={form.first_name} onChange={(event) => update("first_name", event.target.value)} />
            </label>
            <label className="field">
              <span>Last name</span>
              <input value={form.last_name} onChange={(event) => update("last_name", event.target.value)} />
            </label>
          </div>
          <div className="form-grid">
            <label className="field">
              <span>Username</span>
              <input value={form.username} onChange={(event) => update("username", event.target.value)} required />
            </label>
            <label className="field">
              <span>Email</span>
              <input type="email" value={form.email} onChange={(event) => update("email", event.target.value)} required />
            </label>
          </div>
          <label className="field">
            <span>I am joining as</span>
            <select value={form.role} onChange={(event) => update("role", event.target.value)}>
              <option value="FARMER">Farmer</option>
              <option value="RESEARCHER">Researcher</option>
            </select>
          </label>
          <div className="form-grid">
            <label className="field">
              <span>Password</span>
              <input
                type="password"
                value={form.password}
                onChange={(event) => update("password", event.target.value)}
                required
                minLength={8}
              />
            </label>
            <label className="field">
              <span>Confirm password</span>
              <input
                type="password"
                value={form.password_confirm}
                onChange={(event) => update("password_confirm", event.target.value)}
                required
                minLength={8}
              />
            </label>
          </div>
          <div className="form-grid">
            <label className="field">
              <span>Phone</span>
              <input value={form.phone} onChange={(event) => update("phone", event.target.value)} />
            </label>
            <label className="field">
              <span>District</span>
              <input value={form.district} onChange={(event) => update("district", event.target.value)} />
            </label>
          </div>
          <label className="field">
            <span>State</span>
            <input value={form.state} onChange={(event) => update("state", event.target.value)} />
          </label>
          <button type="submit" className="button button-primary button-block" disabled={submitting}>
            {submitting ? <Spinner label="Creating account" /> : <>Create account <ArrowRight size={17} /></>}
          </button>
        </form>

        <p className="auth-switch">
          Already registered? <Link to="/login">Sign in</Link>
        </p>
      </div>
    </AuthLayout>
  );
}
