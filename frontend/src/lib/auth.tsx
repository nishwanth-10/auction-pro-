"use client";

import { createContext, useContext, useState, useEffect, useCallback, type ReactNode } from "react";
import { signInWithPopup, signOut as fbSignOut } from "firebase/auth";
import { api, ApiError } from "./api";
import { getFirebaseAuth, googleProvider, githubProvider } from "./firebase";
import type { User } from "@/types";

interface AuthContextType {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, first_name: string, last_name: string) => Promise<void>;
  loginWithGoogle: () => Promise<void>;
  loginWithGithub: () => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    const token = typeof window !== "undefined" ? localStorage.getItem("access_token") : null;
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const data = await api.get<User>("/api/v1/auth/me");
      setUser(data);
    } catch {
      setUser(null);
      localStorage.removeItem("access_token");
      localStorage.removeItem("refresh_token");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const exchangeFirebaseToken = async () => {
    const auth = getFirebaseAuth();
    const currentUser = auth.currentUser;
    if (!currentUser) throw new Error("No Firebase user");
    const idToken = await currentUser.getIdToken();
    const data = await api.post<{ access_token: string; refresh_token: string }>(
      "/api/v1/auth/firebase",
      { id_token: idToken },
      { withAuth: false }
    );
    localStorage.setItem("access_token", data.access_token);
    localStorage.setItem("refresh_token", data.refresh_token);
    await refreshUser();
  };

  const login = async (email: string, password: string) => {
    const data = await api.post<{ access_token: string; refresh_token: string }>(
      "/api/v1/auth/login",
      { email, password },
      { withAuth: false }
    );
    localStorage.setItem("access_token", data.access_token);
    localStorage.setItem("refresh_token", data.refresh_token);
    await refreshUser();
  };

  const register = async (email: string, password: string, first_name: string, last_name: string) => {
    const data = await api.post<{ access_token: string; refresh_token: string }>(
      "/api/v1/auth/register",
      { email, password, confirm_password: password, first_name, last_name },
      { withAuth: false }
    );
    localStorage.setItem("access_token", data.access_token);
    localStorage.setItem("refresh_token", data.refresh_token);
    await refreshUser();
  };

  const loginWithGoogle = async () => {
    const auth = getFirebaseAuth();
    await signInWithPopup(auth, googleProvider);
    await exchangeFirebaseToken();
  };

  const loginWithGithub = async () => {
    const auth = getFirebaseAuth();
    await signInWithPopup(auth, githubProvider);
    await exchangeFirebaseToken();
  };

  const logout = async () => {
    try {
      const auth = getFirebaseAuth();
      await fbSignOut(auth);
    } catch {}
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, loginWithGoogle, loginWithGithub, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
