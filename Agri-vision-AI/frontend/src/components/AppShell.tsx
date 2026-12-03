import {
  Bell,
  BrainCircuit,
  ChevronRight,
  Droplets,
  FlaskConical,
  LayoutDashboard,
  Leaf,
  LogOut,
  Menu,
  ScanLine,
  Sprout,
  TrendingUp,
  UserRound,
  Users,
  Wallet,
  X,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";

import { api } from "../lib/api";
import { initials } from "../lib/format";
import { useAuth } from "../context/AuthContext";

interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
  end?: boolean;
}

interface NavGroup {
  label?: string;
  items: NavItem[];
}

const workspaceNav: NavItem[] = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/farms", label: "Farms", icon: Sprout },
  { to: "/crop-advisor", label: "Crop advisor", icon: Leaf },
  { to: "/disease-scan", label: "Disease scan", icon: ScanLine },
  { to: "/yield-forecast", label: "Yield forecast", icon: TrendingUp },
  { to: "/soil", label: "Soil & nutrition", icon: FlaskConical },
  { to: "/irrigation", label: "Irrigation", icon: Droplets },
  { to: "/finance", label: "Finance", icon: Wallet },
];

export function AppShell() {
  const { user, isAdmin, logout } = useAuth();
  const location = useLocation();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [unread, setUnread] = useState(0);

  const loadUnread = () => {
    api
      .get<{ unread: number }>("/notifications/unread_count/")
      .then((response) => setUnread(response.data.unread))
      .catch(() => setUnread(0));
  };

  useEffect(() => {
    loadUnread();
    const interval = window.setInterval(loadUnread, 60000);
    const handleChange = () => loadUnread();
    window.addEventListener("agrivision:notifications", handleChange);
    return () => {
      window.clearInterval(interval);
      window.removeEventListener("agrivision:notifications", handleChange);
    };
  }, []);

  useEffect(() => {
    setMobileOpen(false);
  }, [location.pathname]);

  const groups: NavGroup[] = [
    { label: "Workspace", items: workspaceNav },
    {
      label: "Intelligence",
      items: [
        { to: "/models", label: "Model registry", icon: BrainCircuit },
        { to: "/notifications", label: "Notifications", icon: Bell },
        ...(isAdmin ? [{ to: "/users", label: "Team & access", icon: Users }] : []),
      ],
    },
    {
      label: "Account",
      items: [{ to: "/profile", label: "My profile", icon: UserRound }],
    },
  ];

  const allItems = groups.flatMap((group) => group.items);
  const activeItem =
    allItems.find((item) =>
      item.end ? location.pathname === item.to : location.pathname.startsWith(item.to),
    ) || workspaceNav[0];

  return (
    <div className="app-shell">
      {mobileOpen ? <button className="sidebar-scrim" onClick={() => setMobileOpen(false)} aria-label="Close navigation" /> : null}
      <aside className={`sidebar ${mobileOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <span className="brand-mark">
            <Leaf size={22} />
          </span>
          <div>
            <strong>AgriVision AI</strong>
            <span>Farm intelligence</span>
          </div>
          <button className="sidebar-close" onClick={() => setMobileOpen(false)} aria-label="Close navigation">
            <X size={18} />
          </button>
        </div>

        <nav className="sidebar-nav">
          {groups.map((group) => (
            <div className="nav-group" key={group.label}>
              {group.label ? <p className="nav-label">{group.label}</p> : null}
              {group.items.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.end}
                    className={({ isActive }) => `nav-link ${isActive ? "nav-link-active" : ""}`}
                  >
                    <Icon size={18} />
                    <span>{item.label}</span>
                    {item.to === "/notifications" && unread > 0 ? (
                      <span className="nav-count">{unread > 99 ? "99+" : unread}</span>
                    ) : null}
                    <ChevronRight size={15} className="nav-chevron" />
                  </NavLink>
                );
              })}
            </div>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="sidebar-user">
            <span className="avatar">{initials(user?.display_name || user?.username || "A")}</span>
            <div>
              <strong>{user?.display_name}</strong>
              <span>{user?.role_display}</span>
            </div>
          </div>
          <button type="button" className="logout-button" onClick={logout}>
            <LogOut size={17} />
            Sign out
          </button>
        </div>
      </aside>

      <div className="app-main">
        <header className="topbar">
          <div className="topbar-left">
            <button className="icon-button mobile-menu" onClick={() => setMobileOpen(true)} aria-label="Open navigation">
              <Menu size={20} />
            </button>
            <div>
              <p className="topbar-kicker">AgriVision AI</p>
              <h2>{activeItem.label}</h2>
            </div>
          </div>
          <div className="topbar-right">
            <NavLink to="/notifications" className="notification-button" aria-label="Notifications">
              <Bell size={19} />
              {unread > 0 ? <span>{unread > 99 ? "99+" : unread}</span> : null}
            </NavLink>
            <NavLink to="/profile" className="topbar-user">
              <span className="avatar avatar-small">{initials(user?.display_name || user?.username || "A")}</span>
              <span>
                <strong>{user?.display_name}</strong>
                <small>{user?.role_display}</small>
              </span>
            </NavLink>
          </div>
        </header>
        <main className="page-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
