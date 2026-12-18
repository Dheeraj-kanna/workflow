"use client";

import React from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, CheckCheck } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { Badge, Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";

interface Notification {
  id: string;
  category: string;
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
}

export default function NotificationsPage() {
  const qc = useQueryClient();

  const { data } = useQuery({
    queryKey: ["notifications"],
    queryFn: () => apiFetch<{ notifications: Notification[] }>("/notifications"),
  });

  const markAllMut = useMutation({
    mutationFn: () => apiFetch("/notifications/read-all", { method: "POST" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["notifications"] });
      qc.invalidateQueries({ queryKey: ["notifications-unread"] });
    },
  });

  const markOneMut = useMutation({
    mutationFn: (id: string) =>
      apiFetch(`/notifications/${id}/read`, { method: "POST" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["notifications"] });
      qc.invalidateQueries({ queryKey: ["notifications-unread"] });
    },
  });

  const items = data?.notifications || [];

  return (
    <div className="p-6 max-w-4xl mx-auto w-full space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Notifications</h1>
          <p className="text-xs text-[var(--fg-muted)]">
            Automatic fallback alerts, provider warnings, and system notices.
          </p>
        </div>
        {items.some((n) => !n.is_read) && (
          <Button size="sm" variant="secondary" onClick={() => markAllMut.mutate()}>
            <CheckCheck className="h-4 w-4" /> Mark All Read
          </Button>
        )}
      </div>

      {items.length === 0 ? (
        <Card className="py-12 text-center text-xs text-[var(--fg-muted)]">
          <Bell className="h-6 w-6 mx-auto mb-2 opacity-50" />
          No notifications yet.
        </Card>
      ) : (
        <div className="space-y-2.5">
          {items.map((n) => (
            <Card
              key={n.id}
              className={`flex items-start justify-between gap-4 ${
                n.is_read ? "opacity-70" : "border-[var(--accent)]/40"
              }`}
            >
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <Badge variant={n.category === "fallback" ? "warning" : "accent"}>
                    {n.category}
                  </Badge>
                  <p className="text-sm font-semibold">{n.title}</p>
                </div>
                <p className="text-xs text-[var(--fg-muted)]">{n.message}</p>
              </div>
              {!n.is_read && (
                <Button size="sm" variant="ghost" onClick={() => markOneMut.mutate(n.id)}>
                  Mark read
                </Button>
              )}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
