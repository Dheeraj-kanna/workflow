"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BookOpen, Brain, Code2, MessageSquare, Plus, Trash2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { Badge, Card, Input, Textarea } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";

export default function ProjectDetailPage() {
  const { id: projectId } = useParams<{ id: string }>();
  const qc = useQueryClient();

  const [instrTitle, setInstrTitle] = useState("");
  const [instrContent, setInstrContent] = useState("");
  const [memTitle, setMemTitle] = useState("");
  const [memContent, setMemContent] = useState("");
  const [memType, setMemType] = useState("decision");

  const { data: projData } = useQuery({
    queryKey: ["project", projectId],
    queryFn: () =>
      apiFetch<{ project: { id: string; name: string; description: string } }>(
        `/projects/${projectId}`
      ),
  });

  const { data: instrData } = useQuery({
    queryKey: ["project-instructions", projectId],
    queryFn: () =>
      apiFetch<{
        instructions: { id: string; title: string; content: string; is_active: boolean }[];
      }>(`/projects/${projectId}/instructions`),
  });

  const { data: memData } = useQuery({
    queryKey: ["project-memory", projectId],
    queryFn: () =>
      apiFetch<{
        memories: {
          id: string;
          memory_type: string;
          title: string;
          content: string;
          source: string;
          is_pinned: boolean;
        }[];
      }>(`/projects/${projectId}/memory`),
  });

  const addInstrMut = useMutation({
    mutationFn: () =>
      apiFetch(`/projects/${projectId}/instructions`, {
        method: "POST",
        body: JSON.stringify({ title: instrTitle, content: instrContent, is_active: true }),
      }),
    onSuccess: () => {
      setInstrTitle("");
      setInstrContent("");
      qc.invalidateQueries({ queryKey: ["project-instructions", projectId] });
    },
  });

  const delInstrMut = useMutation({
    mutationFn: (iid: string) =>
      apiFetch(`/projects/${projectId}/instructions/${iid}`, { method: "DELETE" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["project-instructions", projectId] }),
  });

  const addMemMut = useMutation({
    mutationFn: () =>
      apiFetch(`/projects/${projectId}/memory`, {
        method: "POST",
        body: JSON.stringify({
          memory_type: memType,
          title: memTitle,
          content: memContent,
          is_pinned: true,
        }),
      }),
    onSuccess: () => {
      setMemTitle("");
      setMemContent("");
      qc.invalidateQueries({ queryKey: ["project-memory", projectId] });
    },
  });

  const delMemMut = useMutation({
    mutationFn: (mid: string) =>
      apiFetch(`/projects/${projectId}/memory/${mid}`, { method: "DELETE" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["project-memory", projectId] }),
  });

  const project = projData?.project;

  return (
    <div className="p-6 max-w-5xl mx-auto w-full space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">{project?.name || "Project"}</h1>
          <p className="text-xs text-[var(--fg-muted)]">{project?.description}</p>
        </div>
        <div className="flex gap-2">
          <Link href={`/workspace?project=${projectId}`}>
            <Button size="sm">
              <MessageSquare className="h-4 w-4" /> Chat in Project
            </Button>
          </Link>
          <Link href={`/ide?project=${projectId}`}>
            <Button variant="secondary" size="sm">
              <Code2 className="h-4 w-4" /> Open IDE
            </Button>
          </Link>
        </div>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        {/* User-Approved Project Instructions */}
        <Card className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold flex items-center gap-2">
              <BookOpen className="h-4 w-4 text-[var(--accent)]" /> Project Instructions
            </h2>
            <Badge variant="accent">Shared Across All Models</Badge>
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              addInstrMut.mutate();
            }}
            className="space-y-2.5"
          >
            <Input
              required
              placeholder="Instruction title (e.g. Coding Standards)"
              value={instrTitle}
              onChange={(e) => setInstrTitle(e.target.value)}
            />
            <Textarea
              required
              rows={3}
              placeholder="Always use strict TypeScript and write unit tests..."
              value={instrContent}
              onChange={(e) => setInstrContent(e.target.value)}
            />
            <Button type="submit" size="sm" disabled={addInstrMut.isPending}>
              <Plus className="h-3.5 w-3.5" /> Add Instruction
            </Button>
          </form>

          <div className="space-y-2 pt-2">
            {(instrData?.instructions || []).map((ins) => (
              <div
                key={ins.id}
                className="rounded-lg border border-[var(--border)] bg-[var(--bg)] p-3 flex items-start justify-between gap-2"
              >
                <div className="space-y-1">
                  <p className="text-xs font-semibold">{ins.title}</p>
                  <p className="text-xs text-[var(--fg-muted)] whitespace-pre-wrap">{ins.content}</p>
                </div>
                <button
                  onClick={() => delInstrMut.mutate(ins.id)}
                  className="text-[var(--fg-muted)] hover:text-red-400 cursor-pointer"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))}
          </div>
        </Card>

        {/* Project Memory & Decisions */}
        <Card className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold flex items-center gap-2">
              <Brain className="h-4 w-4 text-blue-400" /> Project Memory & Decisions
            </h2>
            <Badge>Preserved on Switch</Badge>
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              addMemMut.mutate();
            }}
            className="space-y-2.5"
          >
            <div className="flex gap-2">
              <select
                value={memType}
                onChange={(e) => setMemType(e.target.value)}
                className="rounded-lg border border-[var(--border)] bg-[var(--bg)] px-2.5 py-2 text-xs"
              >
                <option value="decision">Decision</option>
                <option value="architecture">Architecture</option>
                <option value="summary">Summary</option>
                <option value="note">Note</option>
              </select>
              <Input
                required
                placeholder="Memory title"
                value={memTitle}
                onChange={(e) => setMemTitle(e.target.value)}
              />
            </div>
            <Textarea
              required
              rows={3}
              placeholder="Key decision or architectural context..."
              value={memContent}
              onChange={(e) => setMemContent(e.target.value)}
            />
            <Button type="submit" size="sm" variant="secondary" disabled={addMemMut.isPending}>
              <Plus className="h-3.5 w-3.5" /> Save to Memory
            </Button>
          </form>

          <div className="space-y-2 pt-2">
            {(memData?.memories || []).map((m) => (
              <div
                key={m.id}
                className="rounded-lg border border-[var(--border)] bg-[var(--bg)] p-3 flex items-start justify-between gap-2"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <Badge>{m.memory_type}</Badge>
                    <p className="text-xs font-semibold">{m.title}</p>
                  </div>
                  <p className="text-xs text-[var(--fg-muted)] whitespace-pre-wrap">{m.content}</p>
                </div>
                <button
                  onClick={() => delMemMut.mutate(m.id)}
                  className="text-[var(--fg-muted)] hover:text-red-400 cursor-pointer"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
