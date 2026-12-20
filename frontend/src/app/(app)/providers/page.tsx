"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, KeyRound, RefreshCw, Shield, Trash2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { Badge, Card, Input } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";

interface ProviderDef {
  id: string;
  slug: string;
  name: string;
  auth_type: string;
  is_supported: boolean;
  description: string;
  docs_url: string | null;
}

interface Connection {
  id: string;
  provider_slug: string;
  provider_name: string;
  label: string;
  connection_type: string;
  masked_key: string;
  status: string;
  last_error: string | null;
}

export default function ProvidersPage() {
  const qc = useQueryClient();
  const [selectedSlug, setSelectedSlug] = useState("openai");
  const [apiKey, setApiKey] = useState("");
  const [label, setLabel] = useState("Default");
  const [validateLive, setValidateLive] = useState(true);
  const [feedback, setFeedback] = useState<{ type: "success" | "error"; text: string } | null>(
    null
  );

  const { data: defsData } = useQuery({
    queryKey: ["providers"],
    queryFn: () => apiFetch<{ providers: ProviderDef[] }>("/providers"),
  });

  const { data: connsData } = useQuery({
    queryKey: ["provider-connections"],
    queryFn: () => apiFetch<{ connections: Connection[] }>("/providers/connections"),
  });

  const connectMut = useMutation({
    mutationFn: () =>
      apiFetch<{ connection: Connection }>("/providers/connections", {
        method: "POST",
        body: JSON.stringify({
          provider_slug: selectedSlug,
          api_key: apiKey,
          label,
          validate_live: validateLive,
        }),
      }),
    onSuccess: (res) => {
      setApiKey("");
      if (res.connection.status === "connected") {
        setFeedback({
          type: "success",
          text: `${res.connection.provider_name} key validated, encrypted, and connected.`,
        });
      } else {
        setFeedback({
          type: "error",
          text: res.connection.last_error || "Provider validation failed.",
        });
      }
      qc.invalidateQueries({ queryKey: ["provider-connections"] });
    },
    onError: (err) =>
      setFeedback({
        type: "error",
        text: err instanceof Error ? err.message : "Connection failed",
      }),
  });

  const validateMut = useMutation({
    mutationFn: (id: string) =>
      apiFetch<{ connection: Connection }>(`/providers/connections/${id}/validate`, {
        method: "POST",
      }),
    onSuccess: (res) => {
      if (res.connection.status === "connected") {
        setFeedback({
          type: "success",
          text: `${res.connection.provider_name} connection verified.`,
        });
      } else {
        setFeedback({
          type: "error",
          text: res.connection.last_error || "Validation failed.",
        });
      }
      qc.invalidateQueries({ queryKey: ["provider-connections"] });
    },
    onError: (err) =>
      setFeedback({
        type: "error",
        text: err instanceof Error ? err.message : "Validation failed",
      }),
  });

  const discoverMut = useMutation({
    mutationFn: (id: string) =>
      apiFetch<{ discovered_count: number }>(`/providers/connections/${id}/discover`, {
        method: "POST",
      }),
    onSuccess: (res) => {
      setFeedback({ type: "success", text: `Discovered ${res.discovered_count} models.` });
      qc.invalidateQueries({ queryKey: ["models"] });
    },
    onError: (err) =>
      setFeedback({
        type: "error",
        text: err instanceof Error ? err.message : "Discovery failed",
      }),
  });

  const deleteMut = useMutation({
    mutationFn: (id: string) => apiFetch(`/providers/connections/${id}`, { method: "DELETE" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["provider-connections"] }),
  });

  const providers = defsData?.providers || [];
  const connections = connsData?.connections || [];

  return (
    <div className="p-6 max-w-5xl mx-auto w-full space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Provider Hub</h1>
        <p className="text-xs text-[var(--fg-muted)]">
          Connect official AI provider API keys. Keys are Fernet-encrypted at rest and never
          returned to the browser.
        </p>
      </div>

      {/* Connect Form */}
      <Card className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold flex items-center gap-2">
            <KeyRound className="h-4 w-4 text-[var(--accent)]" /> Connect API Key
          </h2>
          <Badge variant="success">
            <Shield className="h-3 w-3" /> Encrypted Server-Side
          </Badge>
        </div>

        {feedback && (
          <p
            className={`text-xs ${
              feedback.type === "error" ? "text-red-400" : "text-emerald-400"
            }`}
          >
            {feedback.text}
          </p>
        )}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            connectMut.mutate();
          }}
          className="grid gap-3 sm:grid-cols-4"
        >
          <select
            value={selectedSlug}
            onChange={(e) => setSelectedSlug(e.target.value)}
            className="rounded-lg border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-xs"
          >
            {providers
              .filter((p) => p.is_supported)
              .map((p) => (
                <option key={p.id} value={p.slug}>
                  {p.name} (API Key)
                </option>
              ))}
          </select>
          <Input
            type="password"
            required
            placeholder="Paste API key..."
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
          />
          <Input
            placeholder="Label (e.g. Default)"
            value={label}
            onChange={(e) => setLabel(e.target.value)}
          />
          <Button type="submit" disabled={connectMut.isPending}>
            {connectMut.isPending ? "Saving..." : "Connect Provider"}
          </Button>
        </form>

        <label className="inline-flex items-center gap-2 text-xs text-[var(--fg-muted)] cursor-pointer">
          <input
            type="checkbox"
            checked={validateLive}
            onChange={(e) => setValidateLive(e.target.checked)}
          />
          Validate key against provider API immediately
        </label>
      </Card>

      {/* Connected Providers */}
      <div className="space-y-3">
        <h2 className="text-sm font-semibold">Connected Providers</h2>
        {connections.length === 0 ? (
          <Card className="text-xs text-[var(--fg-muted)]">
            No API keys connected yet.
          </Card>
        ) : (
          <div className="space-y-2.5">
            {connections.map((c) => (
              <Card key={c.id} className="flex flex-wrap items-center justify-between gap-4">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <p className="text-sm font-semibold">{c.provider_name}</p>
                    <Badge>{c.label}</Badge>
                    <Badge variant={c.status === "connected" ? "success" : "danger"}>
                      {c.status}
                    </Badge>
                  </div>
                  <p className="text-xs font-mono text-[var(--fg-muted)]">{c.masked_key}</p>
                  {c.last_error && (
                    <p className="text-xs text-red-400">{c.last_error}</p>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => validateMut.mutate(c.id)}
                    disabled={validateMut.isPending}
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" /> Validate
                  </Button>
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => discoverMut.mutate(c.id)}
                    disabled={discoverMut.isPending}
                  >
                    <RefreshCw className="h-3.5 w-3.5" /> Discover Models
                  </Button>
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={() => deleteMut.mutate(c.id)}
                  >
                    <Trash2 className="h-3.5 w-3.5 text-red-400" />
                  </Button>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>

      {/* Provider Catalog */}
      <div className="space-y-3">
        <h2 className="text-sm font-semibold">Supported & Planned Integrations</h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {providers.map((p) => (
            <Card key={p.id} className="space-y-2">
              <div className="flex items-center justify-between">
                <p className="text-sm font-semibold">{p.name}</p>
                <Badge variant={p.is_supported ? "accent" : "default"}>
                  {p.is_supported ? p.auth_type : `planned (${p.auth_type})`}
                </Badge>
              </div>
              <p className="text-xs text-[var(--fg-muted)]">{p.description}</p>
            </Card>
          ))}
        </div>
      </div>
    </div>
  );
}
