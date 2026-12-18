"use client";

import React, { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import { Card, Input } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { useWorkspaceStore } from "@/store/workspace";

interface UserMe {
  name: string;
  email: string;
  settings: {
    theme: "dark" | "light";
    routing_mode: string;
    auto_fallback_enabled: boolean;
    require_fallback_confirmation: boolean;
    max_estimated_request_cost_usd: number | null;
  };
}

export default function SettingsPage() {
  const qc = useQueryClient();
  const { setTheme } = useWorkspaceStore();

  const { data } = useQuery({
    queryKey: ["users-me"],
    queryFn: () => apiFetch<UserMe>("/users/me"),
  });

  const [name, setName] = useState("");
  const [routingMode, setRoutingMode] = useState("manual");
  const [autoFallback, setAutoFallback] = useState(true);
  const [maxCost, setMaxCost] = useState("");
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    if (data) {
      setName(data.name);
      setRoutingMode(data.settings.routing_mode);
      setAutoFallback(data.settings.auto_fallback_enabled);
      setMaxCost(
        data.settings.max_estimated_request_cost_usd != null
          ? String(data.settings.max_estimated_request_cost_usd)
          : ""
      );
    }
  }, [data]);

  const saveMut = useMutation({
    mutationFn: async () => {
      await apiFetch("/users/me", {
        method: "PATCH",
        body: JSON.stringify({ name }),
      });
      await apiFetch("/users/me/settings", {
        method: "PATCH",
        body: JSON.stringify({
          routing_mode: routingMode,
          auto_fallback_enabled: autoFallback,
          max_estimated_request_cost_usd: maxCost ? Number(maxCost) : 0,
        }),
      });
    },
    onSuccess: () => {
      setSavedMsg("Settings saved.");
      qc.invalidateQueries({ queryKey: ["users-me"] });
      qc.invalidateQueries({ queryKey: ["auth-me"] });
    },
  });

  return (
    <div className="p-6 max-w-3xl mx-auto w-full space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Account & Routing Settings</h1>
        <p className="text-xs text-[var(--fg-muted)]">
          Manage your profile, theme, model routing mode, and cost guardrails.
        </p>
      </div>

      <Card className="space-y-4">
        <h2 className="text-sm font-semibold">Profile</h2>
        <div className="grid gap-3 sm:grid-cols-2">
          <div className="space-y-1">
            <label className="text-xs font-medium">Display Name</label>
            <Input value={name} onChange={(e) => setName(e.target.value)} />
          </div>
          <div className="space-y-1">
            <label className="text-xs font-medium">Email</label>
            <Input disabled value={data?.email || ""} />
          </div>
        </div>
      </Card>

      <Card className="space-y-4">
        <h2 className="text-sm font-semibold">Model Router & Fallback</h2>
        <div className="space-y-3 text-xs">
          <div className="space-y-1">
            <label className="font-medium">Routing Mode</label>
            <select
              value={routingMode}
              onChange={(e) => setRoutingMode(e.target.value)}
              className="w-full rounded-lg border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-xs"
            >
              <option value="manual">Manual (User selects model per conversation)</option>
              <option value="assisted_auto">Assisted Automatic</option>
            </select>
          </div>

          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={autoFallback}
              onChange={(e) => setAutoFallback(e.target.checked)}
            />
            <span>Enable automatic fallback on rate limits, quota exhaustion, or outages</span>
          </label>

          <div className="space-y-1">
            <label className="font-medium">Max Estimated Cost Per Request (USD, optional)</label>
            <Input
              type="number"
              step="0.01"
              min="0"
              placeholder="e.g. 0.50 (leave empty for no limit)"
              value={maxCost}
              onChange={(e) => setMaxCost(e.target.value)}
            />
          </div>
        </div>

        <div className="flex items-center justify-between pt-2">
          {savedMsg ? <span className="text-xs text-emerald-400">{savedMsg}</span> : <span />}
          <Button onClick={() => saveMut.mutate()} disabled={saveMut.isPending}>
            {saveMut.isPending ? "Saving..." : "Save Settings"}
          </Button>
        </div>
      </Card>

      <Card className="flex items-center justify-between">
        <div>
          <h2 className="text-sm font-semibold">Appearance</h2>
          <p className="text-xs text-[var(--fg-muted)]">Switch between dark and light themes.</p>
        </div>
        <div className="flex gap-2">
          <Button size="sm" variant="secondary" onClick={() => setTheme("dark")}>
            Dark
          </Button>
          <Button size="sm" variant="secondary" onClick={() => setTheme("light")}>
            Light
          </Button>
        </div>
      </Card>
    </div>
  );
}
