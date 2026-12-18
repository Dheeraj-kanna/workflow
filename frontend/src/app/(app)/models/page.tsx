"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Cpu } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatTokens } from "@/lib/utils";
import { Badge, Card } from "@/components/ui/Card";

interface AIModel {
  id: string;
  provider_slug: string;
  provider_name: string;
  model_id: string;
  display_name: string;
  context_window: number;
  max_output_tokens: number;
  input_cost_per_1m_usd: number;
  output_cost_per_1m_usd: number;
  tier: string;
  capabilities: string[];
}

export default function ModelsPage() {
  const [filterProvider, setFilterProvider] = useState<string>("all");

  const { data, isLoading } = useQuery({
    queryKey: ["models"],
    queryFn: () => apiFetch<{ models: AIModel[] }>("/models"),
  });

  const models = (data?.models || []).filter(
    (m) => filterProvider === "all" || m.provider_slug === filterProvider
  );

  return (
    <div className="p-6 max-w-5xl mx-auto w-full space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Model Registry</h1>
          <p className="text-xs text-[var(--fg-muted)]">
            Supported models, capabilities, context windows, and timestamped pricing tables.
          </p>
        </div>
        <select
          value={filterProvider}
          onChange={(e) => setFilterProvider(e.target.value)}
          className="rounded-lg border border-[var(--border)] bg-[var(--surface)] px-3 py-1.5 text-xs"
        >
          <option value="all">All Providers</option>
          <option value="openai">OpenAI</option>
          <option value="gemini">Google Gemini</option>
          <option value="anthropic">Anthropic Claude</option>
        </select>
      </div>

      {isLoading ? (
        <p className="text-xs text-[var(--fg-muted)]">Loading models...</p>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2">
          {models.map((m) => (
            <Card key={m.id} className="space-y-3">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <Cpu className="h-4 w-4 text-[var(--accent)]" />
                    <h2 className="text-sm font-semibold">{m.display_name}</h2>
                  </div>
                  <p className="text-xs font-mono text-[var(--fg-muted)] mt-0.5">
                    {m.provider_name} · {m.model_id}
                  </p>
                </div>
                <Badge variant="accent">{m.tier}</Badge>
              </div>

              <div className="grid grid-cols-3 gap-2 text-xs rounded-lg bg-[var(--bg)] p-2.5 border border-[var(--border)]">
                <div>
                  <p className="text-[10px] text-[var(--fg-muted)]">Context</p>
                  <p className="font-mono font-medium">{formatTokens(m.context_window)}</p>
                </div>
                <div>
                  <p className="text-[10px] text-[var(--fg-muted)]">Input / 1M</p>
                  <p className="font-mono font-medium">${m.input_cost_per_1m_usd.toFixed(2)}</p>
                </div>
                <div>
                  <p className="text-[10px] text-[var(--fg-muted)]">Output / 1M</p>
                  <p className="font-mono font-medium">${m.output_cost_per_1m_usd.toFixed(2)}</p>
                </div>
              </div>

              <div className="flex flex-wrap gap-1.5">
                {m.capabilities.map((cap) => (
                  <Badge key={cap}>{cap}</Badge>
                ))}
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
