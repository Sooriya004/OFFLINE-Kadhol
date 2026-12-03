import React, { useEffect, useState } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Compass,
  Heart,
  LogOut,
  MessageCircle,
  PanelLeftClose,
  PanelLeftOpen,
  Sparkles,
  User,
  Users,
} from "lucide-react";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import type { ConversationsListResponse, IncomingLikeOut } from "../types/api";

const SIDEBAR_STORAGE_KEY = "offline_sidebar_collapsed";

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, profile, logout } = useAuth();
  const location = useLocation();
  const [collapsed, setCollapsed] = useState<boolean>(() => {
    try {
      return localStorage.getItem(SIDEBAR_STORAGE_KEY) === "true";
    } catch {
      return false;
    }
  });

  useEffect(() => {
    try {
      localStorage.setItem(SIDEBAR_STORAGE_KEY, String(collapsed));
    } catch {
      // ignore storage errors
    }
  }, [collapsed]);

  const { data: incoming } = useQuery({
    queryKey: ["likes", "incoming"],
    queryFn: () => api.get<IncomingLikeOut[]>("/likes/incoming"),
    enabled: !!user,
    staleTime: 15_000,
  });

  const { data: convData } = useQuery({
    queryKey: ["conversations"],
    queryFn: () => api.get<ConversationsListResponse>("/conversations"),
    enabled: !!user,
    staleTime: 10_000,
  });

  const incomingCount = incoming?.length || 0;
  const unreadTotal = convData?.conversations.reduce((acc, c) => acc + c.unread_count, 0) || 0;

  const navItems = [
    { to: "/discover", label: "Discover", icon: Compass },
    { to: "/ai-match", label: "AI Match", icon: Sparkles },
    {
      to: "/interests",
      label: "Likes",
      icon: Heart,
      badge: incomingCount > 0 ? incomingCount : undefined,
    },
    {
      to: "/connect",
      label: "Chat",
      icon: MessageCircle,
      badge: unreadTotal > 0 ? unreadTotal : undefined,
    },
    { to: "/friends", label: "Friends", icon: Users },
    { to: "/profile", label: "Profile", icon: User },
  ];

  const isNavItemActive = (to: string) =>
    location.pathname === to ||
    (to === "/discover" && location.pathname.startsWith("/users/")) ||
    (to === "/ai-match" && location.pathname.startsWith("/ai-match")) ||
    (to === "/connect" && location.pathname.startsWith("/connect")) ||
    (to === "/friends" && location.pathname.startsWith("/friends")) ||
    (to === "/profile" &&
      (location.pathname.startsWith("/profile") ||
        location.pathname === "/settings" ||
        location.pathname === "/safety"));

  return (
    <div className="min-h-screen bg-canvas text-ink flex flex-col md:flex-row">
      {/* Desktop Sidebar — smoothly collapses between expanded (248px) and minimized icons (76px) */}
      <aside
        className={`hidden md:flex md:flex-col md:fixed md:inset-y-0 md:left-0 z-30 bg-surface border-r border-border transition-all duration-200 ease-editorial justify-between overflow-hidden ${
          collapsed ? "md:w-[76px] px-3 py-6" : "md:w-[248px] px-4 py-6"
        }`}
      >
        <div className="space-y-6">
          {/* Header with smooth collapse/expand icon */}
          <div
            className={`flex items-center ${
              collapsed ? "flex-col gap-3" : "justify-between px-1"
            }`}
          >
            <Link
              to="/discover"
              title="OFFLINE"
              className="group overflow-hidden whitespace-nowrap"
            >
              {collapsed ? (
                <span className="font-serif text-[26px] leading-none text-ink group-hover:text-terracotta transition-colors">
                  O
                </span>
              ) : (
                <div>
                  <div className="font-serif text-[25px] leading-none text-ink group-hover:text-terracotta transition-colors">
                    OFFLINE
                  </div>
                  <p className="text-xs text-muted-strong mt-1">Less scrolling. More living.</p>
                </div>
              )}
            </Link>

            <button
              type="button"
              onClick={() => setCollapsed((c) => !c)}
              aria-label={collapsed ? "Expand sidebar" : "Minimize sidebar"}
              aria-expanded={!collapsed}
              title={collapsed ? "Expand sidebar" : "Minimize sidebar"}
              className="p-2 rounded-control text-muted-strong hover:text-ink hover:bg-canvas border border-transparent hover:border-border transition-colors shrink-0"
            >
              {collapsed ? (
                <PanelLeftOpen className="w-[18px] h-[18px]" />
              ) : (
                <PanelLeftClose className="w-[18px] h-[18px]" />
              )}
            </button>
          </div>

          {/* 5 Clean Primary Navigation Items */}
          <nav className="space-y-1.5" aria-label="Main navigation">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = isNavItemActive(item.to);
              const isFriends = item.to === "/friends";

              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  title={collapsed ? item.label : undefined}
                  aria-label={item.label}
                  className={`relative flex items-center rounded-control text-[14px] font-medium transition-all duration-150 ease-editorial ${
                    collapsed ? "justify-center px-0 py-3" : "justify-between px-3.5 py-2.5"
                  } ${
                    isActive
                      ? isFriends
                        ? "bg-sage-soft text-success border border-sage/30"
                        : "bg-peach/55 text-ink border border-terracotta/30"
                      : "text-muted-strong hover:bg-canvas hover:text-ink border border-transparent"
                  }`}
                >
                  <span className="flex items-center gap-3 min-w-0">
                    <Icon
                      className={`w-[18px] h-[18px] shrink-0 ${
                        isActive ? (isFriends ? "text-success" : "text-terracotta") : "text-muted-strong"
                      }`}
                    />
                    {!collapsed && <span className="truncate">{item.label}</span>}
                  </span>

                  {item.badge ? (
                    collapsed ? (
                      <span className="absolute top-1.5 right-2.5 w-4 h-4 rounded-full bg-terracotta text-surface text-[10px] font-semibold flex items-center justify-center">
                        {item.badge}
                      </span>
                    ) : (
                      <span className="text-xs font-semibold px-2 py-0.5 rounded-control bg-terracotta text-surface">
                        {item.badge}
                      </span>
                    )
                  ) : null}
                </NavLink>
              );
            })}
          </nav>
        </div>

        {/* Footer Account & Sign Out */}
        <div className="space-y-2 border-t border-border pt-4">
          {!collapsed && (
            <div className="px-2 pb-1">
              <p className="text-[13px] font-medium text-ink truncate">
                {profile?.display_name || user?.email}
              </p>
              <p className="text-xs text-muted-strong truncate">{profile?.location || "Worldwide"}</p>
            </div>
          )}

          <button
            type="button"
            onClick={logout}
            title={collapsed ? "Sign out" : undefined}
            aria-label="Sign out"
            className={`w-full flex items-center rounded-control text-[13px] font-medium text-muted-strong hover:text-ink hover:bg-canvas border border-transparent hover:border-border transition-colors ${
              collapsed ? "justify-center py-2.5 px-0" : "gap-2.5 px-3.5 py-2.5"
            }`}
          >
            <LogOut className="w-4 h-4 shrink-0" />
            {!collapsed && <span>Sign out</span>}
          </button>
        </div>
      </aside>

      {/* Mobile Header */}
      <header className="md:hidden sticky top-0 z-30 bg-surface/95 backdrop-blur-sm border-b border-border px-4 py-3 flex items-center justify-between">
        <Link to="/discover" className="flex items-baseline gap-2">
          <span className="font-serif text-[22px] text-ink">OFFLINE</span>
          <span className="text-xs font-medium text-muted-strong">{profile?.location || "Real life first"}</span>
        </Link>
        <span className="text-xs text-muted-strong">{profile?.display_name}</span>
      </header>

      {/* Main Content Canvas */}
      <main
        className={`flex-1 pb-24 md:pb-12 transition-all duration-200 ease-editorial ${
          collapsed ? "md:pl-[76px]" : "md:pl-[248px]"
        }`}
      >
        <div className="max-w-5xl mx-auto px-4 sm:px-8 py-6 sm:py-9">{children}</div>
      </main>

      {/* Mobile Bottom Navigation */}
      <nav
        className="md:hidden fixed bottom-0 inset-x-0 z-40 bg-surface/95 backdrop-blur-sm border-t border-border px-2 py-1.5 flex items-center justify-around"
        aria-label="Mobile navigation"
      >
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = isNavItemActive(item.to);
          const isFriends = item.to === "/friends";

          return (
            <NavLink
              key={item.to}
              to={item.to}
              className={`relative flex flex-col items-center gap-1 px-3 py-1.5 rounded-control text-xs font-medium transition-colors ${
                isActive
                  ? isFriends
                    ? "text-success bg-sage-soft/70"
                    : "text-terracotta bg-peach/45"
                  : "text-muted-strong"
              }`}
            >
              <Icon className="w-5 h-5" />
              <span>{item.label}</span>
              {item.badge ? (
                <span className="absolute top-0.5 right-1.5 w-4 h-4 rounded-full bg-terracotta text-surface text-[10px] font-semibold flex items-center justify-center">
                  {item.badge}
                </span>
              ) : null}
            </NavLink>
          );
        })}
      </nav>
    </div>
  );
}
