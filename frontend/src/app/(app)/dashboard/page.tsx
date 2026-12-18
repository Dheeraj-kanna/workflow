"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowRight,
  BarChart3,
  Code2,
  FolderKanban,
  MessageSquare,
  Plug,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatCurrency, formatTokens } from "@/lib/utils";
import { Badge, Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";

export default function DashboardPage() {
  const { data: projectsData } = useQuery({
    queryKey: ["projects"],
    queryFn: () => apiFetch<{ projects: { id: string; name: string; description: string }[] }>("/projects"),
  });

  const { data: connData } = useQuery({
    queryKey: ["provider-connections"],
    queryFn: () =>
      apiFetch<{ connections: { id: string; provider_name: string; status: string; masked_key: string }[] }>(
        "/providers/connections"
      ),
  });

  const { data: usageData } = useQuery({
    queryKey: ["usage-analytics-30"],
    queryFn: () =>
      apiFetch<{
        summary: {
          total_requests: number;
          total_tokens: number;
          estimated_cost_usd: number;
        };
      }>("/usage/analytics?days=30"),
  });

  const projects = projectsData?.projects || [];
  const connections = connData?.connections || [];
  const summary = usageData?.summary || {
    total_requests: 0,
    total_tokens: 0,
    estimated_cost_usd: 0,
  };

  return (
    <div className="p-6 max-w-6xl mx-auto w-full space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Dashboard</h1>
          <p className="text-xs text-[var(--fg-muted)]">
            Unified overview of your providers, projects, and AI usage.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Link href="/workspace">
            <Button size="sm">
              <MessageSquare className="h-4 w-4" /> Open AI Workspace
            </Button>
          </Link>
          <Link href="/ide">
            <Button variant="secondary" size="sm">
              <Code2 className="h-4 w-4" /> Coding IDE
            </Button>
          </Link>
        </div>
      </div>

      {/* Real Usage Metrics */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="space-y-1">
          <p className="text-xs text-[var(--fg-muted)]">Connected Providers</p>
          <p className="text-2xl font-bold">
            {connections.filter((c) => c.status === "connected").length}
          </p>
          <Link href="/providers" className="text-xs text-[var(--accent)] hover:underline inline-flex items-center gap-1">
            Manage keys <ArrowRight className="h-3 w-3" />
          </Link>
        </Card>
        <Card className="space-y-1">
          <p className="text-xs text-[var(--fg-muted)]">Active Projects</p>
          <p className="text-2xl font-bold">{projects.length}</p>
          <Link href="/projects" className="text-xs text-[var(--accent)] hover:underline inline-flex items-center gap-1">
            View projects <ArrowRight className="h-3 w-3" />
          </Link>
        </Card>
        <Card className="space-y-1">
          <p className="text-xs text-[var(--fg-muted)]">30d Tokens</p>
          <p className="text-2xl font-bold">{formatTokens(summary.total_tokens)}</p>
          <p className="text-[11px] text-[var(--fg-muted)]">{summary.total_requests} requests</p>
        </Card>
        <Card className="space-y-1">
          <p className="text-xs text-[var(--fg-muted)]">30d Est. Cost</p>
          <p className="text-2xl font-bold">{formatCurrency(summary.estimated_cost_usd)}</p>
          <Link href="/usage" className="text-xs text-[var(--accent)] hover:underline inline-flex items-center gap-1">
            Usage analytics <ArrowRight className="h-3 w-3" />
          </Link>
        </Card>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        {/* Recent Projects */}
        <Card className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold flex items-center gap-2">
              <FolderKanban className="h-4 w-4 text-[var(--accent)]" /> Projects
            </h2>
            <Link href="/projects" className="text-xs text-[var(--accent)] hover:underline">
              All projects
            </Link>
          </div>
          {projects.length === 0 ? (
            <div className="rounded-lg border border-dashed border-[var(--border)] p-6 text-center space-y-2">
              <p className="text-xs text-[var(--fg-muted)]">No projects created yet.</p>
              <Link href="/projects">
                <Button size="sm" variant="secondary">Create First Project</Button>
              </Link>
            </div>
          ) : (
            <div className="space-y-2">
              {projects.slice(0, 5).map((p) => (
                <Link
                  key={p.id}
                  href={`/projects/${p.id}`}
                  className="block rounded-lg border border-[var(--border)] bg-[var(--bg)] p-3 hover:border-[var(--accent)]/50 transition-colors"
                >
                  <p className="text-sm font-medium">{p.name}</p>
                  <p className="text-xs text-[var(--fg-muted)] truncate">
                    {p.description || "No description"}
                  </p>
                </Link>
              ))}
            </div>
          )}
        </Card>

        {/* Provider Status */}
        <Card className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold flex items-center gap-2">
              <Plug className="h-4 w-4 text-[var(--accent)]" /> Provider Connections
            </h2>
            <Link href="/providers" className="text-xs text-[var(--accent)] hover:underline">
              Configure
            </Link>
          </div>
          {connections.length === 0 ? (
            <div className="rounded-lg border border-dashed border-[var(--border)] p-6 text-center space-y-2">
              <p className="text-xs text-[var(--fg-muted)]">
                Connect an OpenAI, Gemini, or Anthropic API key to start chatting.
              </p>
              <Link href="/providers">
                <Button size="sm" variant="secondary">Connect Provider</Button>
              </Link>
            </div>
          ) : (
            <div className="space-y-2">
              {connections.map((c) => (
                <div
                  key={c.id}
                  className="flex items-center justify-between rounded-lg border border-[var(--border)] bg-[var(--bg)] p-3"
                >
                  <div>
                    <p className="text-sm font-medium">{c.provider_name}</p>
                    <p className="text-xs font-mono text-[var(--fg-muted)]">{c.masked_key}</p>
                  </div>
                  <Badge variant={c.status === "connected" ? "success" : "danger"}>
                    {c.status}
                  </Badge>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
