"use client";

import React, { Suspense, useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  Check,
  Copy,
  FileText,
  Layers,
  MessageSquarePlus,
  Paperclip,
  RefreshCw,
  RotateCcw,
  Search,
  Send,
  Square,
  Trash2,
  X,
} from "lucide-react";
import { API_BASE, apiFetch, getAuthToken, streamChat, StreamEvent } from "@/lib/api";
import { Badge, Input } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { MarkdownMessage } from "@/components/chat/MarkdownMessage";
import { useWorkspaceStore } from "@/store/workspace";

interface Project {
  id: string;
  name: string;
}

interface Conversation {
  id: string;
  project_id: string;
  title: string;
  active_provider_slug: string | null;
  active_model_id: string | null;
}

interface Message {
  id: string;
  role: string;
  content: string;
  provider_slug: string | null;
  model_id: string | null;
  status: string;
  input_tokens: number;
  output_tokens: number;
  error_message?: string | null;
}

interface AIModel {
  id: string;
  provider_slug: string;
  provider_name: string;
  model_id: string;
  display_name: string;
  capabilities: string[];
}

function WorkspaceContent() {
  const searchParams = useSearchParams();
  const qc = useQueryClient();
  const {
    activeProjectId,
    setActiveProjectId,
    activeConversationId,
    setActiveConversationId,
    selectedProvider,
    selectedModel,
    setSelectedModel,
  } = useWorkspaceStore();

  const [convSearch, setConvSearch] = useState("");
  const [prompt, setPrompt] = useState("");
  const [streamingText, setStreamingText] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);
  const [contextBanner, setContextBanner] = useState<string | null>(null);
  const [fallbackBanner, setFallbackBanner] = useState<string | null>(null);
  const [streamError, setStreamError] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [attachedFileIds, setAttachedFileIds] = useState<string[]>([]);
  const [showAttachMenu, setShowAttachMenu] = useState(false);
  const [uploadingFile, setUploadingFile] = useState(false);
  const abortRef = useRef<AbortController | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const { data: projData } = useQuery({
    queryKey: ["projects"],
    queryFn: () => apiFetch<{ projects: Project[] }>("/projects"),
  });

  const { data: modelsData } = useQuery({
    queryKey: ["models"],
    queryFn: () => apiFetch<{ models: AIModel[] }>("/models"),
  });

  const { data: convsData } = useQuery({
    queryKey: ["conversations", activeProjectId, convSearch],
    queryFn: () => {
      const qs = new URLSearchParams();
      if (activeProjectId) qs.set("project_id", activeProjectId);
      if (convSearch) qs.set("search", convSearch);
      return apiFetch<{ conversations: Conversation[] }>(`/conversations?${qs.toString()}`);
    },
    enabled: !!activeProjectId,
  });

  const { data: convDetail } = useQuery({
    queryKey: ["conversation", activeConversationId],
    queryFn: () =>
      apiFetch<{ conversation: Conversation & { messages: Message[] } }>(
        `/conversations/${activeConversationId}`
      ),
    enabled: !!activeConversationId,
  });

  const { data: filesData } = useQuery({
    queryKey: ["project-files", activeProjectId],
    queryFn: () =>
      apiFetch<{ files: { id: string; path: string; name: string }[] }>(
        `/projects/${activeProjectId}/files`
      ),
    enabled: !!activeProjectId,
  });

  useEffect(() => {
    const paramProj = searchParams.get("project");
    if (paramProj) {
      setActiveProjectId(paramProj);
    } else if (!activeProjectId && projData?.projects?.length) {
      setActiveProjectId(projData.projects[0].id);
    }
  }, [searchParams, projData, activeProjectId, setActiveProjectId]);

  useEffect(() => {
    if (!activeConversationId && convsData?.conversations?.length) {
      setActiveConversationId(convsData.conversations[0].id);
    }
  }, [convsData, activeConversationId, setActiveConversationId]);

  const createConvMut = useMutation({
    mutationFn: () =>
      apiFetch<{ conversation: Conversation }>("/conversations", {
        method: "POST",
        body: JSON.stringify({
          project_id: activeProjectId,
          title: "New Conversation",
          provider_slug: selectedProvider,
          model_id: selectedModel,
        }),
      }),
    onSuccess: (res) => {
      setActiveConversationId(res.conversation.id);
      qc.invalidateQueries({ queryKey: ["conversations", activeProjectId] });
    },
  });

  const deleteConvMut = useMutation({
    mutationFn: (id: string) => apiFetch(`/conversations/${id}`, { method: "DELETE" }),
    onSuccess: (_, id) => {
      if (activeConversationId === id) setActiveConversationId(null);
      qc.invalidateQueries({ queryKey: ["conversations", activeProjectId] });
    },
  });

  async function ensureConversation(): Promise<string | null> {
    if (activeConversationId) return activeConversationId;
    if (!activeProjectId) return null;
    const res = await createConvMut.mutateAsync();
    return res.conversation.id;
  }

  async function handleSend(overridePrompt?: string) {
    const text = (overridePrompt ?? prompt).trim();
    if (!text || isStreaming) return;
    const convId = await ensureConversation();
    if (!convId) return;

    if (!overridePrompt) setPrompt("");
    setStreamError(null);
    setFallbackBanner(null);
    setStreamingText("");
    setIsStreaming(true);

    const ctrl = new AbortController();
    abortRef.current = ctrl;

    try {
      await streamChat(
        {
          conversation_id: convId,
          prompt: text,
          provider_slug: selectedProvider,
          model_id: selectedModel,
          attached_file_ids: attachedFileIds.length > 0 ? attachedFileIds : undefined,
        },
        (ev: StreamEvent) => {
          if (ev.type === "context_prepared") {
            setContextBanner(
              `Context prepared for ${ev.provider}/${ev.model}: ~${ev.estimated_input_tokens} tokens (${ev.included_instructions} instructions, ${ev.included_memories} memories, ${ev.included_files?.length || 0} files)`
            );
          } else if (ev.type === "delta" && ev.text) {
            setStreamingText((prev) => prev + ev.text);
          } else if (ev.type === "fallback") {
            setFallbackBanner(
              `Switched from ${ev.from_provider}/${ev.from_model} to ${ev.to_provider}/${ev.to_model} (${ev.reason}: ${ev.message || "provider error"})`
            );
          } else if (ev.type === "error") {
            setStreamError(ev.message || "Provider request failed.");
          } else if (ev.type === "done") {
            setStreamingText("");
          }
        },
        ctrl.signal
      );
    } catch (err) {
      if ((err as Error).name !== "AbortError") {
        setStreamError(err instanceof Error ? err.message : "Streaming error");
      }
    } finally {
      setIsStreaming(false);
      abortRef.current = null;
      qc.invalidateQueries({ queryKey: ["conversation", convId] });
      qc.invalidateQueries({ queryKey: ["conversations", activeProjectId] });
    }
  }

  function handleCopy(id: string, text: string) {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 1500);
  }

  async function handleFileUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file || !activeProjectId) return;
    setUploadingFile(true);
    setStreamError(null);
    try {
      const formData = new FormData();
      formData.append("file", file);
      const token = getAuthToken();
      const res = await fetch(`${API_BASE}/api/v1/projects/${activeProjectId}/files/upload`, {
        method: "POST",
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : undefined,
        body: formData,
      });
      if (!res.ok) {
        const d = await res.json().catch(() => ({}));
        throw new Error(d?.detail || "File upload failed.");
      }
      const data = await res.json();
      if (data?.file?.id) {
        setAttachedFileIds((prev) => (prev.includes(data.file.id) ? prev : [...prev, data.file.id]));
      }
      qc.invalidateQueries({ queryKey: ["project-files", activeProjectId] });
    } catch (err) {
      setStreamError(err instanceof Error ? err.message : "File upload failed.");
    } finally {
      setUploadingFile(false);
      e.target.value = "";
    }
  }

  const projects = projData?.projects || [];
  const projectFiles = filesData?.files || [];
  const models = modelsData?.models || [];
  const activeModelObj = models.find(
    (m) => m.provider_slug === selectedProvider && m.model_id === selectedModel
  );
  const messages = convDetail?.conversation?.messages || [];

  return (
    <div className="flex h-screen overflow-hidden">
      {/* Left Conversation Sidebar */}
      <div className="w-64 shrink-0 border-r border-[var(--border)] bg-[var(--surface)]/60 flex flex-col">
        <div className="p-3 border-b border-[var(--border)] space-y-2.5">
          <label className="text-[11px] font-medium uppercase tracking-wider text-[var(--fg-muted)]">
            Active Project
          </label>
          <select
            value={activeProjectId || ""}
            onChange={(e) => {
              setActiveProjectId(e.target.value || null);
              setActiveConversationId(null);
            }}
            className="w-full rounded-lg border border-[var(--border)] bg-[var(--bg)] px-2.5 py-1.5 text-xs"
          >
            {projects.length === 0 && <option value="">No projects yet</option>}
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>

          <Button
            size="sm"
            className="w-full"
            disabled={!activeProjectId || createConvMut.isPending}
            onClick={() => createConvMut.mutate()}
          >
            <MessageSquarePlus className="h-3.5 w-3.5" /> New Conversation
          </Button>

          <div className="relative">
            <Search className="h-3.5 w-3.5 absolute left-2.5 top-2.5 text-[var(--fg-muted)]" />
            <Input
              placeholder="Search chats..."
              value={convSearch}
              onChange={(e) => setConvSearch(e.target.value)}
              className="pl-8 py-1.5 text-xs"
            />
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-2 space-y-1">
          {(convsData?.conversations || []).map((c) => (
            <div
              key={c.id}
              onClick={() => setActiveConversationId(c.id)}
              className={`group flex items-center justify-between rounded-lg px-2.5 py-2 text-xs cursor-pointer ${
                activeConversationId === c.id
                  ? "bg-[var(--accent-soft)] text-[var(--accent)]"
                  : "text-[var(--fg-muted)] hover:bg-[var(--surface-elevated)] hover:text-[var(--fg)]"
              }`}
            >
              <span className="truncate flex-1">{c.title}</span>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  deleteConvMut.mutate(c.id);
                }}
                className="opacity-0 group-hover:opacity-100 hover:text-red-400 p-0.5 cursor-pointer"
              >
                <Trash2 className="h-3 w-3" />
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Model Switcher Bar */}
        <div className="h-14 shrink-0 border-b border-[var(--border)] px-4 flex items-center justify-between gap-4 bg-[var(--surface)]/40">
          <div className="flex items-center gap-3 min-w-0">
            <select
              aria-label="Model selector"
              value={`${selectedProvider}::${selectedModel}`}
              onChange={(e) => {
                const [prov, mod] = e.target.value.split("::");
                setSelectedModel(prov, mod);
              }}
              className="rounded-lg border border-[var(--border)] bg-[var(--bg)] px-3 py-1.5 text-xs font-medium"
            >
              {models.map((m) => (
                <option key={m.id} value={`${m.provider_slug}::${m.model_id}`}>
                  {m.provider_name} — {m.display_name}
                </option>
              ))}
            </select>

            <div className="hidden sm:flex items-center gap-1.5">
              {activeModelObj?.capabilities.slice(0, 4).map((cap) => (
                <Badge key={cap}>{cap}</Badge>
              ))}
            </div>
          </div>

          {messages.length > 0 && (
            <Button
              size="sm"
              variant="ghost"
              disabled={isStreaming}
              onClick={() => {
                const lastUser = [...messages].reverse().find((m) => m.role === "user");
                if (lastUser) handleSend(lastUser.content);
              }}
            >
              <RefreshCw className="h-3.5 w-3.5" /> Regenerate
            </Button>
          )}
        </div>

        {/* Context & Fallback Banners */}
        {(contextBanner || fallbackBanner || streamError) && (
          <div className="px-4 py-2 border-b border-[var(--border)] space-y-1.5 bg-[var(--surface)]/30 text-xs">
            {contextBanner && (
              <div className="flex items-center gap-2 text-[var(--fg-muted)]">
                <Layers className="h-3.5 w-3.5 text-[var(--accent)]" />
                <span>{contextBanner}</span>
              </div>
            )}
            {fallbackBanner && (
              <div className="flex items-center gap-2 text-amber-400">
                <AlertTriangle className="h-3.5 w-3.5" />
                <span>{fallbackBanner}</span>
              </div>
            )}
            {streamError && (
              <div className="flex items-center gap-2 text-red-400">
                <AlertTriangle className="h-3.5 w-3.5" />
                <span>{streamError}</span>
              </div>
            )}
          </div>
        )}

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-5">
          {!activeProjectId ? (
            <div className="h-full flex items-center justify-center text-xs text-[var(--fg-muted)]">
              Create a project in the Projects tab to start chatting.
            </div>
          ) : messages.length === 0 && !isStreaming ? (
            <div className="h-full flex flex-col items-center justify-center text-center space-y-2">
              <Layers className="h-8 w-8 text-[var(--accent)] opacity-70" />
              <p className="text-sm font-medium">Shared Project Context Ready</p>
              <p className="text-xs text-[var(--fg-muted)] max-w-md">
                Switch between OpenAI, Gemini, and Claude at any time. Your project instructions,
                files, and conversation history stay synchronized.
              </p>
            </div>
          ) : (
            <>
              {messages.map((m, idx) => {
                const prevUserMsg =
                  m.role === "assistant"
                    ? [...messages.slice(0, idx)].reverse().find((x) => x.role === "user")
                    : undefined;
                return (
                  <div
                    key={m.id}
                    className={`flex flex-col ${m.role === "user" ? "items-end" : "items-start"}`}
                  >
                    <div
                      className={`max-w-3xl rounded-xl px-4 py-3 text-sm leading-relaxed ${
                        m.role === "user"
                          ? "bg-[var(--accent)] text-[var(--accent-fg)] whitespace-pre-wrap"
                          : "border border-[var(--border)] bg-[var(--surface)]"
                      }`}
                    >
                      {m.role === "assistant" ? (
                        m.content ? (
                          <MarkdownMessage content={m.content} />
                        ) : (
                          <span className="text-red-400">
                            {m.error_message ? `Error: ${m.error_message}` : "Empty response"}
                          </span>
                        )
                      ) : (
                        m.content
                      )}
                    </div>
                    <div className="mt-1 flex items-center gap-2 text-[11px] text-[var(--fg-muted)]">
                      {m.provider_slug && (
                        <span>
                          {m.provider_slug}/{m.model_id}
                        </span>
                      )}
                      {(m.input_tokens > 0 || m.output_tokens > 0) && (
                        <span>
                          · {m.input_tokens} in / {m.output_tokens} out
                        </span>
                      )}
                      {m.role === "assistant" && m.content && (
                        <button
                          type="button"
                          title="Copy response"
                          onClick={() => handleCopy(m.id, m.content)}
                          className="hover:text-[var(--fg)] inline-flex items-center gap-1 cursor-pointer"
                        >
                          {copiedId === m.id ? (
                            <Check className="h-3 w-3 text-emerald-400" />
                          ) : (
                            <Copy className="h-3 w-3" />
                          )}
                        </button>
                      )}
                      {m.role === "assistant" && prevUserMsg && !isStreaming && (
                        <button
                          type="button"
                          title="Regenerate with current model"
                          onClick={() => handleSend(prevUserMsg.content)}
                          className="hover:text-[var(--fg)] inline-flex items-center gap-1 cursor-pointer"
                        >
                          <RotateCcw className="h-3 w-3" />
                          <span>{m.error_message ? "Retry" : "Regenerate"}</span>
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}

              {isStreaming && (
                <div className="flex flex-col items-start">
                  <div className="max-w-3xl rounded-xl border border-[var(--border)] bg-[var(--surface)] px-4 py-3 text-sm leading-relaxed">
                    {streamingText ? (
                      <MarkdownMessage content={streamingText} />
                    ) : (
                      <span className="text-[var(--fg-muted)]">Thinking...</span>
                    )}
                  </div>
                </div>
              )}
            </>
          )}
        </div>

        {/* Input Composer */}
        <div className="border-t border-[var(--border)] p-4 bg-[var(--surface)]/30 space-y-2">
          {attachedFileIds.length > 0 && (
            <div className="mx-auto max-w-4xl flex flex-wrap gap-1.5">
              {attachedFileIds.map((fid) => {
                const f = projectFiles.find((x) => x.id === fid);
                return (
                  <span
                    key={fid}
                    className="inline-flex items-center gap-1.5 rounded-full border border-[var(--border)] bg-[var(--surface)] px-2.5 py-0.5 text-[11px]"
                  >
                    <FileText className="h-3 w-3 text-[var(--fg-muted)]" />
                    <span>{f?.path || fid}</span>
                    <button
                      type="button"
                      onClick={() =>
                        setAttachedFileIds((prev) => prev.filter((id) => id !== fid))
                      }
                      className="text-[var(--fg-muted)] hover:text-[var(--fg)] cursor-pointer"
                    >
                      <X className="h-3 w-3" />
                    </button>
                  </span>
                );
              })}
            </div>
          )}

          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
            className="mx-auto max-w-4xl flex gap-2 relative"
          >
            <input
              ref={fileInputRef}
              type="file"
              className="hidden"
              onChange={handleFileUpload}
            />
            <Button
              type="button"
              variant="secondary"
              disabled={!activeProjectId || isStreaming || uploadingFile}
              onClick={() => setShowAttachMenu((v) => !v)}
              title="Attach or upload project file"
            >
              <Paperclip className="h-4 w-4" />
            </Button>

            {showAttachMenu && (
              <div className="absolute bottom-12 left-0 z-20 w-72 rounded-xl border border-[var(--border)] bg-[var(--surface)] p-2 shadow-xl space-y-1.5">
                <div className="flex items-center justify-between px-2 py-1">
                  <span className="text-[11px] font-semibold uppercase tracking-wider text-[var(--fg-muted)]">
                    Project Files
                  </span>
                  <button
                    type="button"
                    onClick={() => {
                      setShowAttachMenu(false);
                      fileInputRef.current?.click();
                    }}
                    className="text-[11px] underline hover:opacity-80 cursor-pointer"
                  >
                    + Upload File
                  </button>
                </div>
                <div className="max-h-44 overflow-y-auto space-y-0.5">
                  {projectFiles.length === 0 ? (
                    <p className="px-2 py-2 text-xs text-[var(--fg-muted)]">
                      No files in this project yet.
                    </p>
                  ) : (
                    projectFiles.map((f) => {
                      const selected = attachedFileIds.includes(f.id);
                      return (
                        <button
                          key={f.id}
                          type="button"
                          onClick={() => {
                            setAttachedFileIds((prev) =>
                              selected ? prev.filter((id) => id !== f.id) : [...prev, f.id]
                            );
                          }}
                          className={`w-full flex items-center justify-between rounded-lg px-2 py-1.5 text-left text-xs cursor-pointer ${
                            selected
                              ? "bg-[var(--accent-soft)] text-[var(--accent)]"
                              : "hover:bg-[var(--surface-elevated)]"
                          }`}
                        >
                          <span className="truncate">{f.path}</span>
                          {selected && <Check className="h-3 w-3 shrink-0" />}
                        </button>
                      );
                    })
                  )}
                </div>
              </div>
            )}

            <Input
              placeholder="Ask anything in this project... (Switch models anytime above)"
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              disabled={!activeProjectId || isStreaming}
            />
            {isStreaming ? (
              <Button
                type="button"
                variant="danger"
                onClick={() => abortRef.current?.abort()}
              >
                <Square className="h-4 w-4" /> Stop
              </Button>
            ) : (
              <Button type="submit" disabled={!activeProjectId || !prompt.trim()}>
                <Send className="h-4 w-4" /> Send
              </Button>
            )}
          </form>
        </div>
      </div>
    </div>
  );
}

export default function WorkspacePage() {
  return (
    <Suspense fallback={<div className="p-6 text-xs">Loading workspace...</div>}>
      <WorkspaceContent />
    </Suspense>
  );
}
