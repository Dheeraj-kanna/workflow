"use client";

import React, { useEffect } from "react";
import Link from "next/link";
import Image from "next/image";
import { usePathname, useRouter } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  BarChart3,
  Bell,
  Code2,
  Cpu,
  FolderKanban,
  History,
  LayoutDashboard,
  LogOut,
  MessageSquare,
  Moon,
  Plug,
  Settings,
  Shield,
  Sun,
} from "lucide-react";
import { apiFetch, clearAuthToken } from "@/lib/api";
import { cn } from "@/lib/utils";
import { useWorkspaceStore } from "@/store/workspace";

interface MeResponse {
  user: {
    id: string;
    email: string;
    name: string;
    auth_provider: string;
    settings?: {
      theme: "dark" | "light";
      default_provider_slug: string | null;
      default_model_id: string | null;
    };
  };
}

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/workspace", label: "AI Workspace", icon: MessageSquare },
  { href: "/projects", label: "Projects", icon: FolderKanban },
  { href: "/ide", label: "Coding IDE", icon: Code2 },
  { href: "/providers", label: "Provider Hub", icon: Plug },
  { href: "/models", label: "Models", icon: Cpu },
  { href: "/usage", label: "Usage Analytics", icon: BarChart3 },
  { href: "/history", label: "Request History", icon: History },
  { href: "/notifications", label: "Notifications", icon: Bell },
  { href: "/settings", label: "Account Settings", icon: Settings },
  { href: "/security", label: "Security & Audit", icon: Shield },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const queryClient = useQueryClient();
  const { theme, toggleTheme, setTheme } = useWorkspaceStore();

  const { data, isLoading, isError } = useQuery({
    queryKey: ["auth-me"],
    queryFn: () => apiFetch<MeResponse>("/auth/me"),
    retry: false,
  });

  const { data: notifData } = useQuery({
    queryKey: ["notifications-unread"],
    queryFn: () =>
      apiFetch<{ notifications: { id: string }[] }>("/notifications?unread_only=true"),
    enabled: !!data?.user,
  });

  useEffect(() => {
    if (isError) {
      router.replace("/signin");
    }
  }, [isError, router]);

  useEffect(() => {
    if (data?.user?.settings?.theme) {
      setTheme(data.user.settings.theme);
    }
  }, [data?.user?.settings?.theme, setTheme]);

  async function handleLogout() {
    try {
      await apiFetch("/auth/logout", { method: "POST" });
    } catch {
      // proceed with client-side cleanup even if network/session already expired
    } finally {
      clearAuthToken();
      queryClient.clear();
      const g = (window as unknown as { google?: { accounts?: { id?: { disableAutoSelect?: () => void } } } }).google;
      g?.accounts?.id?.disableAutoSelect?.();
      router.push("/signin");
    }
  }

  if (isLoading || !data?.user) {
    return (
      <div className="min-h-screen flex items-center justify-center text-sm text-[var(--fg-muted)]">
        <Activity className="h-4 w-4 animate-spin mr-2" /> Loading workflow...
      </div>
    );
  }

  const unreadCount = notifData?.notifications?.length || 0;

  return (
    <div className="min-h-screen flex bg-[var(--bg)] text-[var(--fg)]">
      {/* Sidebar */}
      <aside className="w-60 shrink-0 border-r border-[var(--border)] bg-[var(--surface)] flex flex-col justify-between">
        <div>
          <div className="h-14 flex items-center gap-2.5 px-4 border-b border-[var(--border)]">
            <Image
              src="/logo.png"
              alt="workflow logo"
              width={28}
              height={28}
              className="h-7 w-7 rounded-lg object-cover"
            />
            <span className="font-semibold text-sm tracking-tight">workflow</span>
          </div>

          <nav className="p-2.5 space-y-0.5">
            {NAV_ITEMS.map((item) => {
              const active =
                pathname === item.href ||
                (item.href !== "/dashboard" && pathname.startsWith(item.href + "/"));
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={cn(
                    "flex items-center justify-between rounded-lg px-3 py-2 text-xs font-medium transition-colors",
                    active
                      ? "bg-[var(--accent-soft)] text-[var(--accent)]"
                      : "text-[var(--fg-muted)] hover:bg-[var(--surface-elevated)] hover:text-[var(--fg)]"
                  )}
                >
                  <span className="flex items-center gap-2.5">
                    <item.icon className="h-4 w-4" />
                    {item.label}
                  </span>
                  {item.href === "/notifications" && unreadCount > 0 && (
                    <span className="rounded-full bg-[var(--accent)] px-1.5 py-0.5 text-[10px] font-semibold text-[var(--accent-fg)]">
                      {unreadCount}
                    </span>
                  )}
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="border-t border-[var(--border)] p-3 space-y-2">
          <div className="px-2 py-1">
            <p className="text-xs font-medium truncate">{data.user.name}</p>
            <p className="text-[11px] text-[var(--fg-muted)] truncate">{data.user.email}</p>
          </div>
          <div className="flex items-center gap-1">
            <button
              onClick={toggleTheme}
              className="flex-1 flex items-center justify-center gap-1.5 rounded-lg border border-[var(--border)] py-1.5 text-xs text-[var(--fg-muted)] hover:text-[var(--fg)] cursor-pointer"
              title="Toggle theme"
            >
              {theme === "dark" ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
              <span>{theme === "dark" ? "Light" : "Dark"}</span>
            </button>
            <button
              onClick={handleLogout}
              className="flex items-center justify-center rounded-lg border border-[var(--border)] px-2.5 py-1.5 text-xs text-[var(--fg-muted)] hover:text-red-400 cursor-pointer"
              title="Sign out"
            >
              <LogOut className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 min-w-0 flex flex-col">{children}</main>
    </div>
  );
}
