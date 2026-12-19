"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import Editor from "@monaco-editor/react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Check,
  FileCode,
  FilePlus,
  Save,
  Search,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import { Badge, Input, Textarea } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { useWorkspaceStore } from "@/store/workspace";

interface ProjectFile {
  id: string;
  path: string;
  name: string;
  language: string;
  content?: string;
}

interface Proposal {
  id: string;
  file_path: string;
  diff_text: string;
  explanation: string;
  status: string;
  provider_slug: string | null;
  model_id: string | null;
}

function IDEContent() {
  const searchParams = useSearchParams();
  const qc = useQueryClient();
  const {
    theme,
    activeProjectId,
    setActiveProjectId,
    selectedProvider,
    selectedModel,
    setSelectedModel,
  } = useWorkspaceStore();

  const [fileSearch, setFileSearch] = useState("");
  const [newFilePath, setNewFilePath] = useState("");
  const [activeFileId, setActiveFileId] = useState<string | null>(null);
  const [editorContent, setEditorContent] = useState("");
  const [aiInstruction, setAiInstruction] = useState("");
  const [outputLog, setOutputLog] = useState<string[]>([
    "workflow Coding Workspace ready. Select or create a file to begin.",
  ]);
  const [bottomTab, setBottomTab] = useState<"output" | "problems" | "terminal">("output");

  const { data: projData } = useQuery({
    queryKey: ["projects"],
    queryFn: () => apiFetch<{ projects: { id: string; name: string }[] }>("/projects"),
  });

  const { data: modelsData } = useQuery({
    queryKey: ["models"],
    queryFn: () =>
      apiFetch<{
        models: { id: string; provider_slug: string; provider_name: string; model_id: string; display_name: string }[];
      }>("/models"),
  });

  const { data: filesData } = useQuery({
    queryKey: ["project-files", activeProjectId, fileSearch],
    queryFn: () => {
      const qs = fileSearch ? `?search=${encodeURIComponent(fileSearch)}` : "";
      return apiFetch<{ files: ProjectFile[] }>(`/projects/${activeProjectId}/files${qs}`);
    },
    enabled: !!activeProjectId,
  });

  const { data: fileDetail } = useQuery({
    queryKey: ["project-file", activeProjectId, activeFileId],
    queryFn: () =>
      apiFetch<{ file: ProjectFile }>(`/projects/${activeProjectId}/files/${activeFileId}`),
    enabled: !!activeProjectId && !!activeFileId,
  });

  const { data: proposalsData } = useQuery({
    queryKey: ["coding-proposals", activeProjectId],
    queryFn: () =>
      apiFetch<{ proposals: Proposal[] }>(`/projects/${activeProjectId}/coding/proposals`),
    enabled: !!activeProjectId,
  });

  useEffect(() => {
    const paramProj = searchParams.get("project");
    if (paramProj) setActiveProjectId(paramProj);
    else if (!activeProjectId && projData?.projects?.length) {
      setActiveProjectId(projData.projects[0].id);
    }
  }, [searchParams, projData, activeProjectId, setActiveProjectId]);

  useEffect(() => {
    if (fileDetail?.file) {
      setEditorContent(fileDetail.file.content || "");
    }
  }, [fileDetail]);

  const saveFileMut = useMutation({
    mutationFn: ({ path, content }: { path: string; content: string }) =>
      apiFetch<{ file: ProjectFile }>(`/projects/${activeProjectId}/files`, {
        method: "POST",
        body: JSON.stringify({ path, content }),
      }),
    onSuccess: (res) => {
      setActiveFileId(res.file.id);
      setOutputLog((l) => [`Saved ${res.file.path}`, ...l]);
      qc.invalidateQueries({ queryKey: ["project-files", activeProjectId] });
      qc.invalidateQueries({ queryKey: ["project-file", activeProjectId, res.file.id] });
    },
    onError: (err) =>
      setOutputLog((l) => [`Error: ${err instanceof Error ? err.message : "Save failed"}`, ...l]),
  });

  const deleteFileMut = useMutation({
    mutationFn: (fid: string) =>
      apiFetch(`/projects/${activeProjectId}/files/${fid}`, { method: "DELETE" }),
    onSuccess: (_, fid) => {
      if (activeFileId === fid) {
        setActiveFileId(null);
        setEditorContent("");
      }
      qc.invalidateQueries({ queryKey: ["project-files", activeProjectId] });
    },
  });

  const proposeMut = useMutation({
    mutationFn: () =>
      apiFetch<{ proposal: Proposal }>(`/projects/${activeProjectId}/coding/proposals`, {
        method: "POST",
        body: JSON.stringify({
          file_path: fileDetail?.file?.path || "untitled.py",
          original_content: editorContent,
          instruction: aiInstruction,
          provider_slug: selectedProvider,
          model_id: selectedModel,
          file_id: activeFileId,
        }),
      }),
    onSuccess: (res) => {
      setAiInstruction("");
      setOutputLog((l) => [`Generated AI diff proposal for ${res.proposal.file_path}`, ...l]);
      qc.invalidateQueries({ queryKey: ["coding-proposals", activeProjectId] });
    },
    onError: (err) =>
      setOutputLog((l) => [`AI Proposal Error: ${err instanceof Error ? err.message : "Failed"}`, ...l]),
  });

  const resolveMut = useMutation({
    mutationFn: ({ pid, accept }: { pid: string; accept: boolean }) =>
      apiFetch(`/projects/${activeProjectId}/coding/proposals/${pid}/resolve`, {
        method: "POST",
        body: JSON.stringify({ accept }),
      }),
    onSuccess: (_, vars) => {
      setOutputLog((l) => [
        `Proposal ${vars.accept ? "accepted and applied" : "rejected"}.`,
        ...l,
      ]);
      qc.invalidateQueries({ queryKey: ["coding-proposals", activeProjectId] });
      qc.invalidateQueries({ queryKey: ["project-file", activeProjectId, activeFileId] });
    },
  });

  const pendingProposals = (proposalsData?.proposals || []).filter((p) => p.status === "pending");

  return (
    <div className="h-screen flex flex-col overflow-hidden">
      {/* Top Bar */}
      <div className="h-12 shrink-0 border-b border-[var(--border)] bg-[var(--surface)] px-4 flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <select
            value={activeProjectId || ""}
            onChange={(e) => {
              setActiveProjectId(e.target.value || null);
              setActiveFileId(null);
            }}
            className="rounded-md border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1 text-xs"
          >
            {(projData?.projects || []).map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
          {fileDetail?.file && (
            <span className="text-xs font-mono text-[var(--fg-muted)]">
              {fileDetail.file.path}
            </span>
          )}
        </div>

        <div className="flex items-center gap-2">
          {fileDetail?.file && (
            <Button
              size="sm"
              onClick={() =>
                saveFileMut.mutate({
                  path: fileDetail.file.path,
                  content: editorContent,
                })
              }
              disabled={saveFileMut.isPending}
            >
              <Save className="h-3.5 w-3.5" /> Save
            </Button>
          )}
        </div>
      </div>

      {/* Main 3-Pane IDE */}
      <div className="flex-1 flex min-h-0">
        {/* Left: File Explorer */}
        <div className="w-60 shrink-0 border-r border-[var(--border)] bg-[var(--surface)]/50 flex flex-col p-2.5 space-y-2.5">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (!newFilePath.trim() || !activeProjectId) return;
              saveFileMut.mutate({ path: newFilePath.trim(), content: "" });
              setNewFilePath("");
            }}
            className="flex gap-1.5"
          >
            <Input
              placeholder="src/main.py"
              value={newFilePath}
              onChange={(e) => setNewFilePath(e.target.value)}
              className="py-1 text-xs"
            />
            <Button type="submit" size="sm" variant="secondary" title="Create file">
              <FilePlus className="h-3.5 w-3.5" />
            </Button>
          </form>

          <div className="relative">
            <Search className="h-3 w-3 absolute left-2.5 top-2.5 text-[var(--fg-muted)]" />
            <Input
              placeholder="Filter files..."
              value={fileSearch}
              onChange={(e) => setFileSearch(e.target.value)}
              className="pl-7 py-1 text-xs"
            />
          </div>

          <div className="flex-1 overflow-y-auto space-y-0.5">
            {(filesData?.files || []).map((f) => (
              <div
                key={f.id}
                onClick={() => setActiveFileId(f.id)}
                className={`group flex items-center justify-between rounded-md px-2 py-1.5 text-xs cursor-pointer ${
                  activeFileId === f.id
                    ? "bg-[var(--accent-soft)] text-[var(--accent)]"
                    : "text-[var(--fg-muted)] hover:bg-[var(--surface-elevated)] hover:text-[var(--fg)]"
                }`}
              >
                <span className="flex items-center gap-1.5 truncate">
                  <FileCode className="h-3.5 w-3.5 shrink-0" />
                  <span className="truncate font-mono">{f.path}</span>
                </span>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    deleteFileMut.mutate(f.id);
                  }}
                  className="opacity-0 group-hover:opacity-100 hover:text-red-400 cursor-pointer"
                >
                  <Trash2 className="h-3 w-3" />
                </button>
              </div>
            ))}
          </div>
        </div>

        {/* Center: Monaco Editor */}
        <div className="flex-1 flex flex-col min-w-0">
          <div className="flex-1 min-h-0">
            {fileDetail?.file ? (
              <Editor
                height="100%"
                language={fileDetail.file.language || "plaintext"}
                theme={theme === "dark" ? "vs-dark" : "light"}
                value={editorContent}
                onChange={(val) => setEditorContent(val ?? "")}
                options={{
                  minimap: { enabled: false },
                  fontSize: 13,
                  automaticLayout: true,
                  scrollBeyondLastLine: false,
                }}
              />
            ) : (
              <div className="h-full flex items-center justify-center text-xs text-[var(--fg-muted)]">
                Select or create a file in the explorer to edit with Monaco.
              </div>
            )}
          </div>

          {/* Bottom Panel */}
          <div className="h-32 shrink-0 border-t border-[var(--border)] bg-[var(--surface)]/40 flex flex-col">
            <div className="flex items-center gap-4 border-b border-[var(--border)] px-3 py-1.5 text-[11px] font-medium">
              {(["output", "problems", "terminal"] as const).map((tab) => (
                <button
                  key={tab}
                  onClick={() => setBottomTab(tab)}
                  className={`uppercase tracking-wider cursor-pointer ${
                    bottomTab === tab ? "text-[var(--accent)]" : "text-[var(--fg-muted)]"
                  }`}
                >
                  {tab}
                </button>
              ))}
            </div>
            <div className="flex-1 overflow-y-auto p-2.5 font-mono text-[11px] text-[var(--fg-muted)] space-y-1">
              {bottomTab === "output" &&
                outputLog.map((line, idx) => <div key={idx}>{line}</div>)}
              {bottomTab === "problems" && <div>No syntax problems reported.</div>}
              {bottomTab === "terminal" && (
                <div>
                  Terminal execution is disabled in MVP for security (unrestricted shell execution
                  is not permitted). Use AI Diff Proposals on the right panel.
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Right: AI Coding Assistant & Diff Review */}
        <div className="w-80 shrink-0 border-l border-[var(--border)] bg-[var(--surface)]/50 flex flex-col p-3 space-y-3 overflow-y-auto">
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-semibold flex items-center gap-1.5">
              <Sparkles className="h-3.5 w-3.5 text-[var(--accent)]" /> AI Code Assistant
            </h2>
            <Badge>Diff Review</Badge>
          </div>

          <select
            value={`${selectedProvider}::${selectedModel}`}
            onChange={(e) => {
              const [prov, mod] = e.target.value.split("::");
              setSelectedModel(prov, mod);
            }}
            className="w-full rounded-md border border-[var(--border)] bg-[var(--bg)] px-2 py-1.5 text-xs"
          >
            {(modelsData?.models || []).map((m) => (
              <option key={m.id} value={`${m.provider_slug}::${m.model_id}`}>
                {m.provider_name} — {m.display_name}
              </option>
            ))}
          </select>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              proposeMut.mutate();
            }}
            className="space-y-2"
          >
            <Textarea
              rows={3}
              required
              disabled={!fileDetail?.file}
              placeholder="Describe code change (e.g. Add type hints and docstrings)..."
              value={aiInstruction}
              onChange={(e) => setAiInstruction(e.target.value)}
              className="text-xs"
            />
            <Button
              type="submit"
              size="sm"
              className="w-full"
              disabled={!fileDetail?.file || proposeMut.isPending}
            >
              {proposeMut.isPending ? "Generating Diff..." : "Propose Modification"}
            </Button>
          </form>

          {pendingProposals.length > 0 && (
            <div className="space-y-3 pt-2 border-t border-[var(--border)]">
              <p className="text-[11px] font-semibold uppercase tracking-wider text-[var(--fg-muted)]">
                Pending Proposals ({pendingProposals.length})
              </p>
              {pendingProposals.map((p) => (
                <div
                  key={p.id}
                  className="rounded-lg border border-[var(--border)] bg-[var(--bg)] p-2.5 space-y-2"
                >
                  <p className="text-xs font-mono font-medium">{p.file_path}</p>
                  <pre className="max-h-48 overflow-auto rounded bg-[var(--surface)] p-2 text-[10px] font-mono text-[var(--fg-muted)]">
                    {p.diff_text || "No textual diff"}
                  </pre>
                  <div className="flex gap-2">
                    <Button
                      size="sm"
                      className="flex-1"
                      onClick={() => resolveMut.mutate({ pid: p.id, accept: true })}
                    >
                      <Check className="h-3.5 w-3.5" /> Accept
                    </Button>
                    <Button
                      size="sm"
                      variant="secondary"
                      className="flex-1"
                      onClick={() => resolveMut.mutate({ pid: p.id, accept: false })}
                    >
                      <X className="h-3.5 w-3.5" /> Reject
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default function IDEPage() {
  return (
    <Suspense fallback={<div className="p-6 text-xs">Loading IDE...</div>}>
      <IDEContent />
    </Suspense>
  );
}
