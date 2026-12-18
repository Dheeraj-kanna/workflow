"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { Lock, ShieldCheck } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { Badge, Card } from "@/components/ui/Card";

interface AuditEntry {
  id: string;
  action: string;
  resource_type: string;
  resource_id: string | null;
  created_at: string;
}

export default function SecurityPage() {
  const { data } = useQuery({
    queryKey: ["audit-logs"],
    queryFn: () => apiFetch<{ logs: AuditEntry[] }>("/audit/logs"),
  });

  return (
    <div className="p-6 max-w-4xl mx-auto w-full space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Security & Audit Log</h1>
        <p className="text-xs text-[var(--fg-muted)]">
          Credential encryption status, session protection, and account security events.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <Card className="space-y-2">
          <div className="flex items-center gap-2 text-sm font-semibold">
            <Lock className="h-4 w-4 text-emerald-400" /> Credential Encryption
          </div>
          <p className="text-xs text-[var(--fg-muted)]">
            Provider API keys are encrypted server-side with Fernet (AES-128-CBC + HMAC) and
            never exposed to browser storage.
          </p>
          <Badge variant="success">Active</Badge>
        </Card>

        <Card className="space-y-2">
          <div className="flex items-center gap-2 text-sm font-semibold">
            <ShieldCheck className="h-4 w-4 text-blue-400" /> Session & Data Isolation
          </div>
          <p className="text-xs text-[var(--fg-muted)]">
            HttpOnly signed session cookies with strict user ownership verification on every
            project, file, and conversation endpoint.
          </p>
          <Badge variant="success">Enforced</Badge>
        </Card>
      </div>

      <Card className="space-y-3">
        <h2 className="text-sm font-semibold">Recent Security & Activity Events</h2>
        <div className="space-y-2">
          {(data?.logs || []).map((log) => (
            <div
              key={log.id}
              className="flex items-center justify-between rounded-lg border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-xs"
            >
              <div className="flex items-center gap-2">
                <Badge>{log.action}</Badge>
                <span className="font-mono text-[var(--fg-muted)]">{log.resource_type}</span>
              </div>
              <span className="text-[11px] text-[var(--fg-muted)]">
                {new Date(log.created_at).toLocaleString()}
              </span>
            </div>
          ))}
          {(data?.logs || []).length === 0 && (
            <p className="text-xs text-[var(--fg-muted)]">No audit events recorded yet.</p>
          )}
        </div>
      </Card>
    </div>
  );
}
