"use client";

import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { endpoints } from "@/lib/api";
import type { AuthResponse, Role, User } from "@/types/api";

interface AuthContextValue {
  user: User | null;
  token: string | null;
  loading: boolean;
  login: (payload: AuthResponse) => void;
  logout: () => void;
  requireRole: (role: Role) => boolean;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    const stored = localStorage.getItem("dqas_token");
    if (!stored) {
      setLoading(false);
      return;
    }
    setToken(stored);
    endpoints.me()
      .then((res) => setUser(res.data))
      .catch(() => {
        localStorage.removeItem("dqas_token");
        setToken(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const value = useMemo<AuthContextValue>(() => ({
    user,
    token,
    loading,
    login: (payload) => {
      localStorage.setItem("dqas_token", payload.token);
      setToken(payload.token);
      setUser(payload.user);
      router.push(payload.user.role === "ADMIN" ? "/admin/dashboard" : "/dashboard");
    },
    logout: () => {
      localStorage.removeItem("dqas_token");
      setToken(null);
      setUser(null);
      router.push("/login");
    },
    requireRole: (role) => user?.role === role
  }), [loading, router, token, user]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}

export function Protected({ children, adminOnly = false }: { children: React.ReactNode; adminOnly?: boolean }) {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (loading) return;
    if (!user) router.replace("/login");
    if (adminOnly && user?.role !== "ADMIN") router.replace("/dashboard");
  }, [adminOnly, loading, router, user]);

  if (loading || !user || (adminOnly && user.role !== "ADMIN")) {
    return <div className="flex min-h-screen items-center justify-center text-sm text-muted-foreground">Đang tải...</div>;
  }
  return <>{children}</>;
}
