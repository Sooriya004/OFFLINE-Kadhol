import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { api, getStoredToken, setStoredToken } from "../lib/api";
import type { AuthResponse, MeProfileOut, UserSummary } from "../types/api";

interface AuthContextValue {
  user: UserSummary | null;
  profile: MeProfileOut | null;
  token: string | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<AuthResponse>;
  register: (payload: {
    email: string;
    password: string;
    display_name: string;
    date_of_birth: string;
    gender: string;
    accepted_terms: boolean;
    accepted_privacy: boolean;
  }) => Promise<AuthResponse>;
  logout: () => void;
  refreshSession: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const queryClient = useQueryClient();
  const [token, setToken] = useState<string | null>(() => getStoredToken());
  const [user, setUser] = useState<UserSummary | null>(null);
  const [profile, setProfile] = useState<MeProfileOut | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  const refreshSession = useCallback(async () => {
    const activeToken = getStoredToken();
    if (!activeToken) {
      setUser(null);
      setProfile(null);
      setLoading(false);
      return;
    }
    try {
      const me = await api.get<UserSummary>("/auth/me");
      setUser(me);
      try {
        const myProfile = await api.get<MeProfileOut>("/profiles/me");
        setProfile(myProfile);
      } catch {
        setProfile(null);
      }
    } catch {
      setStoredToken(null);
      setToken(null);
      setUser(null);
      setProfile(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshSession();
  }, [refreshSession]);

  const login = useCallback(
    async (email: string, password: string) => {
      const res = await api.post<AuthResponse>("/auth/login", { email, password });
      setStoredToken(res.access_token);
      setToken(res.access_token);
      setUser(res.user);
      queryClient.clear();
      await refreshSession();
      return res;
    },
    [queryClient, refreshSession]
  );

  const register = useCallback(
    async (payload: {
      email: string;
      password: string;
      display_name: string;
      date_of_birth: string;
      gender: string;
      accepted_terms: boolean;
      accepted_privacy: boolean;
    }) => {
      const res = await api.post<AuthResponse>("/auth/register", payload);
      setStoredToken(res.access_token);
      setToken(res.access_token);
      setUser(res.user);
      queryClient.clear();
      await refreshSession();
      return res;
    },
    [queryClient, refreshSession]
  );

  const logout = useCallback(() => {
    setStoredToken(null);
    setToken(null);
    setUser(null);
    setProfile(null);
    queryClient.clear();
  }, [queryClient]);

  return (
    <AuthContext.Provider value={{ user, profile, token, loading, login, register, logout, refreshSession }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
