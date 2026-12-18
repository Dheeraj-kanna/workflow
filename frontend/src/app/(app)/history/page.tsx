"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import { formatCurrency } from "@/lib/utils";
import { Badge, Card } from "@/components/ui/Card";

interface HistoryItem {
  id: string;
  provider_slug: string;
  model_id: string;
  input_tokens: number;
  output_tokens: number;
  estimated_cost_usd: number;
  usage_source: string;
  cost_source: string;
  duration_ms: number;
  status: string;
  error_message: string | null;
  created_at: string;
}

interface SwitchItem {
  id: string;
  from_provider: string;
  from_model: string;
  to_provider: string;
  to_model: string;
  reason: string;
  was_automatic: boolean;
  created_at: string;
}

export default function HistoryPage() {
  const { data: histData } = useQuery({
    queryKey: ["usage-history"],
    queryFn: () => apiFetch<{ history: HistoryItem[] }>("/usage/history"),
  });

  const { data: swData } = useQuery({
    queryKey: ["usage-switches"],
    queryFn: () => apiFetch<{ switches: SwitchItem[] }>("/usage/switches"),
  });

  return (
    <div className="p-6 max-w-5xl mx-auto w-full space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Request & Switch History</h1>
        <p className="text-xs text-[var(--fg-muted)]">
          Full audit trail of model invocations, token sources, errors, and model switches.
        </p>
      </div>

      <Card className="space-y-3 overflow-x-auto">
        <h2 className="text-sm font-semibold">Recent AI Requests</h2>
        <table className="w-full text-left text-xs">
          <thead className="border-b border-[var(--border)] text-[var(--fg-muted)]">
            <tr>
              <th className="py-2 pr-4">Model</th>
              <th className="py-2 pr-4">Status</th>
              <th className="py-2 pr-4">Tokens (In/Out)</th>
              <th className="py-2 pr-4">Source</th>
              <th className="py-2 pr-4">Est. Cost</th>
              <th className="py-2">Latency</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--border)]">
            {(histData?.history || []).map((r) => (
              <tr key={r.id}>
                <td className="py-2.5 pr-4 font-mono">
                  {r.provider_slug}/{r.model_id}
                </td>
                <td className="py-2.5 pr-4">
                  <Badge variant={r.status === "failed" ? "danger" : "success"}>
                    {r.status}
                  </Badge>
                </td>
                <td className="py-2.5 pr-4 font-mono">
                  {r.input_tokens} / {r.output_tokens}
                </td>
                <td className="py-2.5 pr-4">{r.usage_source}</td>
                <td className="py-2.5 pr-4 font-mono">{formatCurrency(r.estimated_cost_usd)}</td>
                <td className="py-2.5 font-mono">{r.duration_ms}ms</td>
              </tr>
            ))}
            {(histData?.history || []).length === 0 && (
              <tr>
                <td colSpan={6} className="py-6 text-center text-[var(--fg-muted)]">
                  No requests recorded yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </Card>

      <Card className="space-y-3">
        <h2 className="text-sm font-semibold">Model Switch Events</h2>
        {(swData?.switches || []).length === 0 ? (
          <p className="text-xs text-[var(--fg-muted)]">No model switches recorded yet.</p>
        ) : (
          <div className="space-y-2">
            {swData?.switches.map((s) => (
              <div
                key={s.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[var(--border)] bg-[var(--bg)] p-3 text-xs"
              >
                <span className="font-mono">
                  {s.from_provider}/{s.from_model} → {s.to_provider}/{s.to_model}
                </span>
                <div className="flex items-center gap-2">
                  <Badge variant={s.was_automatic ? "warning" : "default"}>
                    {s.was_automatic ? "Automatic Fallback" : "Manual"}
                  </Badge>
                  <span className="text-[var(--fg-muted)]">{s.reason}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
