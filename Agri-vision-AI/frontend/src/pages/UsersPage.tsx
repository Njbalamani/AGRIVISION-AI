import { ClipboardList, Pencil, Plus, Power, ShieldCheck, UserCheck, Users } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import type { FormEvent } from "react";

import { EmptyState } from "../components/EmptyState";
import { ErrorBanner } from "../components/ErrorBanner";
import { LoadingScreen, Spinner } from "../components/LoadingScreen";
import { Modal } from "../components/Modal";
import { PageHeader } from "../components/PageHeader";
import { StatCard } from "../components/StatCard";
import { StatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { api, getErrorMessage } from "../lib/api";
import { formatDateTime, formatNumber } from "../lib/format";
import type { AuditLog, Paginated, Role, User } from "../types/api";

const ROLES: Array<{ value: Role; label: string }> = [
  { value: "SUPER_ADMIN", label: "Super admin" },
  { value: "AGRICULTURAL_ADMIN", label: "Agricultural admin" },
  { value: "AGRICULTURAL_EXPERT", label: "Agricultural expert" },
  { value: "FARMER", label: "Farmer" },
  { value: "RESEARCHER", label: "Researcher" },
];

const emptyForm = {
  username: "",
  email: "",
  first_name: "",
  last_name: "",
  role: "FARMER" as Role,
  phone: "",
  password: "",
  is_active: true,
  is_verified: false,
};

export function UsersPage() {
  const { user: currentUser } = useAuth();
  const [users, setUsers] = useState<User[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);
  const [tab, setTab] = useState<"users" | "audit">("users");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<User | null>(null);
  const [form, setForm] = useState(emptyForm);
  const [submitting, setSubmitting] = useState(false);
  const [modalError, setModalError] = useState("");
  const [workingId, setWorkingId] = useState<number | null>(null);

  const load = async () => {
    const [userResponse, auditResponse] = await Promise.all([
      api.get<Paginated<User>>("/users/"),
      api.get<Paginated<AuditLog>>("/audit-logs/"),
    ]);
    setUsers(userResponse.data.results);
    setAuditLogs(auditResponse.data.results);
  };

  useEffect(() => {
    load()
      .catch((loadError) => setError(getErrorMessage(loadError)))
      .finally(() => setLoading(false));
  }, []);

  const filteredUsers = useMemo(() => {
    const needle = search.trim().toLowerCase();
    if (!needle) return users;
    return users.filter((item) =>
      [item.username, item.email, item.display_name, item.role_display]
        .join(" ")
        .toLowerCase()
        .includes(needle),
    );
  }, [search, users]);

  const activeCount = users.filter((item) => item.is_active !== false).length;
  const adminCount = users.filter((item) => ["SUPER_ADMIN", "AGRICULTURAL_ADMIN"].includes(item.role)).length;

  const openCreate = () => {
    setEditing(null);
    setForm(emptyForm);
    setModalError("");
    setModalOpen(true);
  };

  const openEdit = (user: User) => {
    setEditing(user);
    setForm({
      username: user.username,
      email: user.email,
      first_name: user.first_name,
      last_name: user.last_name,
      role: user.role,
      phone: user.phone,
      password: "",
      is_active: user.is_active !== false,
      is_verified: user.is_verified,
    });
    setModalError("");
    setModalOpen(true);
  };

  const update = (field: keyof typeof form, value: string | boolean) => {
    setForm((current) => ({ ...current, [field]: value }));
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setSubmitting(true);
    setModalError("");
    try {
      const payload: Record<string, unknown> = {
        email: form.email,
        first_name: form.first_name,
        last_name: form.last_name,
        role: form.role,
        phone: form.phone,
        is_active: form.is_active,
        is_verified: form.is_verified,
      };
      if (!editing) payload.username = form.username;
      if (form.password) payload.password = form.password;
      if (editing) {
        await api.patch(`/users/${editing.id}/`, payload);
      } else {
        await api.post("/users/", payload);
      }
      setModalOpen(false);
      await load();
    } catch (submitError) {
      setModalError(getErrorMessage(submitError));
    } finally {
      setSubmitting(false);
    }
  };

  const toggleActive = async (user: User) => {
    if (user.id === currentUser?.id) {
      setError("You cannot deactivate your own account.");
      return;
    }
    if (!window.confirm(`${user.is_active === false ? "Reactivate" : "Deactivate"} ${user.display_name}?`)) return;
    setWorkingId(user.id);
    setError("");
    try {
      await api.post(`/users/${user.id}/toggle_active/`);
      await load();
    } catch (toggleError) {
      setError(getErrorMessage(toggleError));
    } finally {
      setWorkingId(null);
    }
  };

  if (loading) return <LoadingScreen label="Loading team directory" />;

  return (
    <div className="page-stack">
      <PageHeader
        title="Team & access"
        subtitle="Manage roles, account status and the audit trail for the platform."
        actions={<button type="button" className="button button-primary" onClick={openCreate}><Plus size={16} /> Add user</button>}
      />
      <ErrorBanner message={error} onDismiss={() => setError("")} />

      <section className="stat-grid">
        <StatCard icon={Users} label="Users" value={formatNumber(users.length)} hint={`${activeCount} active`} />
        <StatCard icon={ShieldCheck} label="Administrators" value={formatNumber(adminCount)} hint="Admin and super admin" tone="blue" />
        <StatCard icon={UserCheck} label="Verified" value={formatNumber(users.filter((item) => item.is_verified).length)} hint="Identity verified" tone="amber" />
        <StatCard icon={ClipboardList} label="Audit events" value={formatNumber(auditLogs.length)} hint="Recorded requests" tone="rose" />
      </section>

      <div className="filter-tabs">
        <button type="button" className={tab === "users" ? "filter-tab active" : "filter-tab"} onClick={() => setTab("users")}>
          Users <span>{users.length}</span>
        </button>
        <button type="button" className={tab === "audit" ? "filter-tab active" : "filter-tab"} onClick={() => setTab("audit")}>
          Audit trail <span>{auditLogs.length}</span>
        </button>
      </div>

      {tab === "users" ? (
        <article className="panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Directory</p>
              <h2>Platform users</h2>
            </div>
            <label className="search-field compact-search">
              <input placeholder="Search users" value={search} onChange={(event) => setSearch(event.target.value)} />
            </label>
          </div>
          {filteredUsers.length ? (
            <div className="table-wrap">
              <table>
                <thead><tr><th>User</th><th>Role</th><th>Phone</th><th>Status</th><th>Joined</th><th /></tr></thead>
                <tbody>
                  {filteredUsers.map((user) => (
                    <tr key={user.id}>
                      <td>
                        <strong>{user.display_name}</strong>
                        <span className="table-sub">{user.email} · @{user.username}</span>
                      </td>
                      <td><StatusBadge value={user.role_display} tone={["SUPER_ADMIN", "AGRICULTURAL_ADMIN"].includes(user.role) ? "blue" : "neutral"} /></td>
                      <td>{user.phone || "—"}</td>
                      <td><StatusBadge value={user.is_active === false ? "Inactive" : "Active"} tone={user.is_active === false ? "rose" : "green"} /></td>
                      <td>{formatDateTime(user.date_joined)}</td>
                      <td>
                        <div className="table-actions">
                          <button type="button" className="icon-button" onClick={() => openEdit(user)} aria-label={`Edit ${user.username}`}>
                            <Pencil size={15} />
                          </button>
                          <button
                            type="button"
                            className={`icon-button ${user.is_active === false ? "" : "subtle-danger"}`}
                            onClick={() => toggleActive(user)}
                            disabled={workingId === user.id || user.id === currentUser?.id}
                            aria-label={`Toggle ${user.username}`}
                          >
                            <Power size={15} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <EmptyState icon={Users} title="No users match" description="Try a different search term." />
          )}
        </article>
      ) : (
        <article className="panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Governance</p>
              <h2>Audit trail</h2>
            </div>
          </div>
          {auditLogs.length ? (
            <div className="table-wrap">
              <table>
                <thead><tr><th>Time</th><th>User</th><th>Action</th><th>Path</th><th>Status</th><th>Description</th></tr></thead>
                <tbody>
                  {auditLogs.slice(0, 50).map((log) => (
                    <tr key={log.id}>
                      <td>{formatDateTime(log.created_at)}</td>
                      <td>{log.user_display || "System"}</td>
                      <td><StatusBadge value={log.action_display || log.action} tone="neutral" /></td>
                      <td><code className="inline-code">{log.method} {log.path}</code></td>
                      <td>{log.status_code ?? "—"}</td>
                      <td>{log.description}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="muted-copy">No audit events recorded yet.</p>
          )}
        </article>
      )}

      <Modal
        open={modalOpen}
        title={editing ? "Edit user" : "Add user"}
        description={editing ? "Update role, contact details, verification or account status." : "Create a staff, expert, farmer or researcher account."}
        onClose={() => setModalOpen(false)}
        wide
        footer={
          <>
            <button type="button" className="button button-ghost" onClick={() => setModalOpen(false)}>Cancel</button>
            <button type="submit" form="user-form" className="button button-primary" disabled={submitting}>
              {submitting ? <Spinner label="Saving" /> : editing ? "Save changes" : "Create user"}
            </button>
          </>
        }
      >
        <ErrorBanner message={modalError} onDismiss={() => setModalError("")} />
        <form id="user-form" className="stack-form" onSubmit={submit}>
          <div className="form-grid">
            <label className="field">
              <span>Username</span>
              <input value={form.username} onChange={(event) => update("username", event.target.value)} disabled={Boolean(editing)} required />
            </label>
            <label className="field"><span>Email</span><input type="email" value={form.email} onChange={(event) => update("email", event.target.value)} required /></label>
          </div>
          <div className="form-grid">
            <label className="field"><span>First name</span><input value={form.first_name} onChange={(event) => update("first_name", event.target.value)} /></label>
            <label className="field"><span>Last name</span><input value={form.last_name} onChange={(event) => update("last_name", event.target.value)} /></label>
          </div>
          <div className="form-grid">
            <label className="field">
              <span>Role</span>
              <select value={form.role} onChange={(event) => update("role", event.target.value)}>
                {ROLES.map((role) => <option value={role.value} key={role.value}>{role.label}</option>)}
              </select>
            </label>
            <label className="field"><span>Phone</span><input value={form.phone} onChange={(event) => update("phone", event.target.value)} /></label>
          </div>
          <label className="field">
            <span>{editing ? "New password (leave blank to keep current)" : "Password"}</span>
            <input type="password" value={form.password} onChange={(event) => update("password", event.target.value)} required={!editing} />
          </label>
          <div className="checkbox-row">
            <label><input type="checkbox" checked={form.is_active} onChange={(event) => update("is_active", event.target.checked)} /> Active</label>
            <label><input type="checkbox" checked={form.is_verified} onChange={(event) => update("is_verified", event.target.checked)} /> Verified</label>
          </div>
        </form>
      </Modal>
    </div>
  );
}
