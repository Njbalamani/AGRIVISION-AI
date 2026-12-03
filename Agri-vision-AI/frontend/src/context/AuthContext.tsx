import { createContext, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";

import { api, tokenStore } from "../lib/api";
import type { User } from "../types/api";

interface LoginPayload {
  username: string;
  password: string;
}

interface RegisterPayload {
  username: string;
  email: string;
  password: string;
  password_confirm: string;
  first_name?: string;
  last_name?: string;
  role?: "FARMER" | "RESEARCHER";
  phone?: string;
  district?: string;
  state?: string;
}

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  isAuthenticated: boolean;
  isPrivileged: boolean;
  isAdmin: boolean;
  login: (payload: LoginPayload) => Promise<User>;
  register: (payload: RegisterPayload) => Promise<User>;
  logout: () => void;
  refreshProfile: () => Promise<void>;
  updateUser: (user: User) => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const cachedUser = tokenStore.getUser() as User | null;
  const [user, setUser] = useState<User | null>(cachedUser);
  const [loading, setLoading] = useState(Boolean(tokenStore.getAccess()));

  useEffect(() => {
    const handleLogout = () => {
      setUser(null);
      setLoading(false);
    };
    window.addEventListener("agrivision:logout", handleLogout);
    return () => window.removeEventListener("agrivision:logout", handleLogout);
  }, []);

  useEffect(() => {
    if (!tokenStore.getAccess()) {
      setLoading(false);
      return;
    }
    let active = true;
    api
      .get<User>("/auth/profile/")
      .then((response) => {
        if (!active) return;
        setUser(response.data);
        tokenStore.setUser(response.data);
      })
      .catch(() => {
        if (!active) return;
        tokenStore.clear();
        setUser(null);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const login = async (payload: LoginPayload) => {
    const response = await api.post<{ access: string; refresh: string; user: User }>(
      "/auth/login/",
      payload,
    );
    tokenStore.setTokens(response.data.access, response.data.refresh);
    tokenStore.setUser(response.data.user);
    setUser(response.data.user);
    return response.data.user;
  };

  const register = async (payload: RegisterPayload) => {
    await api.post<User>("/auth/register/", payload);
    return login({ username: payload.username, password: payload.password });
  };

  const logout = () => {
    tokenStore.clear();
    setUser(null);
    window.dispatchEvent(new Event("agrivision:logout"));
  };

  const refreshProfile = async () => {
    const response = await api.get<User>("/auth/profile/");
    setUser(response.data);
    tokenStore.setUser(response.data);
  };

  const updateUser = (nextUser: User) => {
    setUser(nextUser);
    tokenStore.setUser(nextUser);
  };

  const value = useMemo<AuthContextValue>(() => {
    const role = user?.role;
    return {
      user,
      loading,
      isAuthenticated: Boolean(user),
      isPrivileged: ["SUPER_ADMIN", "AGRICULTURAL_ADMIN", "AGRICULTURAL_EXPERT"].includes(role || ""),
      isAdmin: ["SUPER_ADMIN", "AGRICULTURAL_ADMIN"].includes(role || ""),
      login,
      register,
      logout,
      refreshProfile,
      updateUser,
    };
  }, [user, loading]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside AuthProvider.");
  return context;
}
