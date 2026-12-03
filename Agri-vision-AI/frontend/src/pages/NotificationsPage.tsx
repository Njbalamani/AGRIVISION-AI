import { AlertTriangle, Bell, CheckCheck, Info, Lightbulb, Server } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";

import { EmptyState } from "../components/EmptyState";
import { ErrorBanner } from "../components/ErrorBanner";
import { LoadingScreen, Spinner } from "../components/LoadingScreen";
import { PageHeader } from "../components/PageHeader";
import { api, getErrorMessage } from "../lib/api";
import { formatDateTime } from "../lib/format";
import type { Notification, Paginated } from "../types/api";

const iconMap: Record<string, LucideIcon> = {
  INFO: Info,
  ALERT: AlertTriangle,
  RECOMMENDATION: Lightbulb,
  SYSTEM: Server,
};

export function NotificationsPage() {
  const navigate = useNavigate();
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [filter, setFilter] = useState<"all" | "unread">("all");
  const [markingAll, setMarkingAll] = useState(false);

  const load = async () => {
    const response = await api.get<Paginated<Notification>>("/notifications/");
    setNotifications(response.data.results);
  };

  useEffect(() => {
    load()
      .catch((loadError) => setError(getErrorMessage(loadError)))
      .finally(() => setLoading(false));
  }, []);

  const unreadCount = notifications.filter((item) => !item.is_read).length;
  const visible = useMemo(
    () => (filter === "unread" ? notifications.filter((item) => !item.is_read) : notifications),
    [filter, notifications],
  );

  const notifyShell = () => window.dispatchEvent(new Event("agrivision:notifications"));

  const markRead = async (notification: Notification) => {
    if (notification.is_read) return;
    try {
      await api.post(`/notifications/${notification.id}/mark_read/`);
      setNotifications((current) =>
        current.map((item) => (item.id === notification.id ? { ...item, is_read: true } : item)),
      );
      notifyShell();
    } catch (markError) {
      setError(getErrorMessage(markError));
    }
  };

  const openNotification = async (notification: Notification) => {
    await markRead(notification);
    if (notification.action_url) {
      navigate(notification.action_url === "/dashboard" ? "/" : notification.action_url);
    }
  };

  const markAll = async () => {
    setMarkingAll(true);
    setError("");
    try {
      await api.post("/notifications/mark_all_read/");
      setNotifications((current) => current.map((item) => ({ ...item, is_read: true })));
      notifyShell();
    } catch (markError) {
      setError(getErrorMessage(markError));
    } finally {
      setMarkingAll(false);
    }
  };

  if (loading) return <LoadingScreen label="Loading notifications" />;

  return (
    <div className="page-stack">
      <PageHeader
        title="Notifications"
        subtitle="Model outputs, field alerts and platform messages, newest first."
        actions={
          unreadCount ? (
            <button type="button" className="button button-secondary" onClick={markAll} disabled={markingAll}>
              {markingAll ? <Spinner label="Updating" /> : <><CheckCheck size={16} /> Mark all as read</>}
            </button>
          ) : null
        }
      />
      <ErrorBanner message={error} onDismiss={() => setError("")} />

      <div className="filter-tabs">
        <button type="button" className={filter === "all" ? "filter-tab active" : "filter-tab"} onClick={() => setFilter("all")}>
          All <span>{notifications.length}</span>
        </button>
        <button type="button" className={filter === "unread" ? "filter-tab active" : "filter-tab"} onClick={() => setFilter("unread")}>
          Unread <span>{unreadCount}</span>
        </button>
      </div>

      {visible.length ? (
        <section className="notification-list">
          {visible.map((notification) => {
            const Icon = iconMap[notification.notification_type] || Bell;
            return (
              <article key={notification.id} className={`notification-item ${notification.is_read ? "" : "notification-unread"}`}>
                <span className={`notification-icon notification-${notification.notification_type.toLowerCase()}`}>
                  <Icon size={19} />
                </span>
                <button type="button" className="notification-main" onClick={() => openNotification(notification)}>
                  <div className="notification-title-row">
                    <strong>{notification.title}</strong>
                    {!notification.is_read ? <span className="unread-dot" /> : null}
                  </div>
                  <p>{notification.message}</p>
                  <span className="notification-meta">
                    {notification.notification_type_display} · {formatDateTime(notification.created_at)}
                  </span>
                </button>
                {!notification.is_read ? (
                  <button type="button" className="button button-ghost button-small" onClick={() => markRead(notification)}>
                    Mark read
                  </button>
                ) : null}
              </article>
            );
          })}
        </section>
      ) : (
        <EmptyState
          icon={Bell}
          title={filter === "unread" ? "No unread notifications" : "No notifications yet"}
          description={
            filter === "unread"
              ? "You are caught up. Switch to All to review older messages."
              : "Recommendations, alerts and system messages will appear here."
          }
        />
      )}
    </div>
  );
}
