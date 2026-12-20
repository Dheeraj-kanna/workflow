"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import { formatCurrency, formatTokens } from "@/lib/utils";
import { Badge, Card } from "@/components/ui/Card";

interface UsageAnalytics {
  period_days: number;
  summary: {
    total_requests: number;
    failed_requests: number;
    rate_limited_requests?: number;
    total_input_tokens: number;
    total_output_tokens: number;
    total_tokens: number;
    estimated_cost_usd: number;
    cost_note: string;
  };
  daily_trend?: {
    date: string;
    requests: number;
    tokens: number;
    estimated_cost_usd: number;
  }[];
  by_provider: {
    provider: string;
    requests: number;
    input_tokens: number;
    output_tokens: number;
    estimated_cost_usd: number;
  }[];
  by_model: {
    provider: string;
    model_id: string;
    requests: number;
    input_tokens: number;
    output_tokens: number;
    estimated_cost_usd: number;
  }[];
}

export default function UsagePage() {
  const [days, setDays] = useState(30);

  const { data, isLoading } = useQuery({
    queryKey: ["usage-analytics", days],
    queryFn: () => apiFetch<UsageAnalytics>(`/usage/analytics?days=${days}`),
  });

  return (
    <div className="p-6 max-w-5xl mx-auto w-full space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Usage Analytics</h1>
          <p className="text-xs text-[var(--fg-muted)]">
            Transparent token and estimated expenditure tracking across providers.
          </p>
        </div>
        <select
          value={days}
          onChange={(e) => setDays(Number(e.target.value))}
          className="rounded-lg border border-[var(--border)] bg-[var(--surface)] px-3 py-1.5 text-xs"
        >
          <option value={7}>Last 7 days</option>
          <option value={30}>Last 30 days</option>
          <option value={90}>Last 90 days</option>
        </select>
      </div>

      {isLoading || !data ? (
        <p className="text-xs text-[var(--fg-muted)]">Loading usage data...</p>
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-4">
            <Card className="space-y-1">
              <p className="text-xs text-[var(--fg-muted)]">Total Requests</p>
              <p className="text-2xl font-bold">{data.summary.total_requests}</p>
              <p className="text-[11px] text-red-400">
                {data.summary.failed_requests} failed · {data.summary.rate_limited_requests ?? 0}{" "}
                rate-limited
              </p>
            </Card>
            <Card className="space-y-1">
              <p className="text-xs text-[var(--fg-muted)]">Input Tokens</p>
              <p className="text-2xl font-bold">{formatTokens(data.summary.total_input_tokens)}</p>
            </Card>
            <Card className="space-y-1">
              <p className="text-xs text-[var(--fg-muted)]">Output Tokens</p>
              <p className="text-2xl font-bold">{formatTokens(data.summary.total_output_tokens)}</p>
            </Card>
            <Card className="space-y-1">
              <div className="flex items-center justify-between">
                <p className="text-xs text-[var(--fg-muted)]">Estimated Cost</p>
                <Badge>Estimated</Badge>
              </div>
              <p className="text-2xl font-bold">{formatCurrency(data.summary.estimated_cost_usd)}</p>
            </Card>
          </div>

          <Card className="space-y-1 text-xs text-[var(--fg-muted)]">
            <p className="font-semibold text-[var(--fg)]">
              Tracked Usage vs. Estimated Costs vs. Provider Billing
            </p>
            <p>{data.summary.cost_note}</p>
            <p>
              You pay OpenAI, Google Gemini, and Anthropic directly through your own connected
              API keys; provider quotas and live balances are managed in each provider&apos;s
              official billing console.
            </p>
          </Card>

          <Card className="space-y-3">
            <h2 className="text-sm font-semibold">Daily Usage Trend</h2>
            {!data.daily_trend || data.daily_trend.length === 0 ? (
              <p className="text-xs text-[var(--fg-muted)]">No daily usage recorded yet.</p>
            ) : (
              <div className="space-y-2">
                {data.daily_trend.slice(-14).map((d) => (
                  <div
                    key={d.date}
                    className="flex items-center justify-between rounded-lg border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-xs"
                  >
                    <span className="font-mono">{d.date}</span>
                    <span className="text-[var(--fg-muted)]">
                      {d.requests} reqs · {formatTokens(d.tokens)} tokens
                    </span>
                    <span className="font-mono font-medium">
                      {formatCurrency(d.estimated_cost_usd)}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </Card>

          <div className="grid gap-6 md:grid-cols-2">
            <Card className="space-y-3">
              <h2 className="text-sm font-semibold">Usage by Provider</h2>
              {data.by_provider.length === 0 ? (
                <p className="text-xs text-[var(--fg-muted)]">No usage recorded yet.</p>
              ) : (
                <div className="space-y-2">
                  {data.by_provider.map((p) => (
                    <div
                      key={p.provider}
                      className="flex items-center justify-between rounded-lg border border-[var(--border)] bg-[var(--bg)] p-3 text-xs"
                    >
                      <div>
                        <p className="font-semibold capitalize">{p.provider}</p>
                        <p className="text-[var(--fg-muted)]">
                          {p.requests} reqs · {formatTokens(p.input_tokens + p.output_tokens)} tokens
                        </p>
                      </div>
                      <span className="font-mono font-medium">
                        {formatCurrency(p.estimated_cost_usd)}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </Card>

            <Card className="space-y-3">
              <h2 className="text-sm font-semibold">Usage by Model</h2>
              {data.by_model.length === 0 ? (
                <p className="text-xs text-[var(--fg-muted)]">No model usage recorded yet.</p>
              ) : (
                <div className="space-y-2">
                  {data.by_model.map((m) => (
                    <div
                      key={`${m.provider}:${m.model_id}`}
                      className="flex items-center justify-between rounded-lg border border-[var(--border)] bg-[var(--bg)] p-3 text-xs"
                    >
                      <div>
                        <p className="font-mono font-medium">{m.model_id}</p>
                        <p className="text-[var(--fg-muted)]">
                          {m.provider} · {m.requests} reqs
                        </p>
                      </div>
                      <span className="font-mono font-medium">
                        {formatCurrency(m.estimated_cost_usd)}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
