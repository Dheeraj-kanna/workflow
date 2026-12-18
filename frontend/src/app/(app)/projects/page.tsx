"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FolderPlus, Trash2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { Button } from "@/components/ui/Button";
import { Card, Input, Textarea } from "@/components/ui/Card";

interface Project {
  id: string;
  name: string;
  description: string;
  updated_at: string;
}

export default function ProjectsPage() {
  const qc = useQueryClient();
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState<string | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: ["projects"],
    queryFn: () => apiFetch<{ projects: Project[] }>("/projects"),
  });

  const createMut = useMutation({
    mutationFn: () =>
      apiFetch("/projects", {
        method: "POST",
        body: JSON.stringify({ name, description }),
      }),
    onSuccess: () => {
      setName("");
      setDescription("");
      setError(null);
      qc.invalidateQueries({ queryKey: ["projects"] });
    },
    onError: (err) => setError(err instanceof Error ? err.message : "Failed to create project"),
  });

  const deleteMut = useMutation({
    mutationFn: (id: string) => apiFetch(`/projects/${id}`, { method: "DELETE" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["projects"] }),
  });

  return (
    <div className="p-6 max-w-5xl mx-auto w-full space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Projects</h1>
        <p className="text-xs text-[var(--fg-muted)]">
          Projects own your instructions, files, memory, and conversations across all AI models.
        </p>
      </div>

      <Card className="space-y-4">
        <h2 className="text-sm font-semibold flex items-center gap-2">
          <FolderPlus className="h-4 w-4 text-[var(--accent)]" /> Create New Project
        </h2>
        {error && <p className="text-xs text-red-400">{error}</p>}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            createMut.mutate();
          }}
          className="grid gap-3 sm:grid-cols-3"
        >
          <Input
            required
            placeholder="Project name (e.g. SaaS Billing API)"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
          <Textarea
            rows={1}
            placeholder="Short description..."
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
          <Button type="submit" disabled={createMut.isPending}>
            {createMut.isPending ? "Creating..." : "Create Project"}
          </Button>
        </form>
      </Card>

      {isLoading ? (
        <p className="text-xs text-[var(--fg-muted)]">Loading projects...</p>
      ) : (data?.projects?.length || 0) === 0 ? (
        <Card className="text-center py-12 text-xs text-[var(--fg-muted)]">
          No projects yet. Create one above to get started.
        </Card>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2">
          {data?.projects.map((p) => (
            <Card key={p.id} className="flex items-start justify-between gap-4">
              <Link href={`/projects/${p.id}`} className="flex-1 min-w-0 space-y-1">
                <h3 className="text-sm font-semibold hover:text-[var(--accent)] transition-colors truncate">
                  {p.name}
                </h3>
                <p className="text-xs text-[var(--fg-muted)] line-clamp-2">
                  {p.description || "No description provided."}
                </p>
              </Link>
              <button
                onClick={() => deleteMut.mutate(p.id)}
                className="text-[var(--fg-muted)] hover:text-red-400 p-1 cursor-pointer"
                title="Delete project"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
