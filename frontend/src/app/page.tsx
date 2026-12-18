import Link from "next/link";
import {
  ArrowRight,
  BarChart3,
  Code2,
  Cpu,
  GitBranch,
  Layers,
  Lock,
  RefreshCw,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { PublicFooter, PublicNavbar } from "@/components/layout/PublicShell";
import { Badge, Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";

export default function LandingPage() {
  return (
    <div className="min-h-screen flex flex-col">
      <PublicNavbar />

      <main className="flex-1">
        {/* Hero */}
        <section className="mx-auto max-w-6xl px-4 pt-20 pb-16 sm:px-6 text-center">
          <Badge variant="accent" className="mb-5">
            <Sparkles className="h-3 w-3" /> Unified Multi-Provider AI Workspace
          </Badge>
          <h1 className="mx-auto max-w-3xl text-4xl font-bold tracking-tight sm:text-6xl">
            Every AI. One Workspace.
          </h1>
          <p className="mx-auto mt-5 max-w-2xl text-base text-[var(--fg-muted)] sm:text-lg">
            Connect your own OpenAI, Google Gemini, and Anthropic Claude API keys.
            Keep your projects, instructions, files, and conversations in one place—and switch
            models mid-thread without losing context.
          </p>
          <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
            <Link href="/signin?mode=register">
              <Button size="lg">
                Launch Workspace <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
            <Link href="/features">
              <Button variant="secondary" size="lg">
                Explore Architecture
              </Button>
            </Link>
          </div>
        </section>

        {/* Product Preview */}
        <section className="mx-auto max-w-6xl px-4 pb-20 sm:px-6">
          <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-4 sm:p-6 shadow-xl">
            <div className="flex items-center justify-between border-b border-[var(--border)] pb-3 mb-4">
              <div className="flex items-center gap-2 text-xs text-[var(--fg-muted)]">
                <span className="h-2.5 w-2.5 rounded-full bg-red-500/70" />
                <span className="h-2.5 w-2.5 rounded-full bg-amber-500/70" />
                <span className="h-2.5 w-2.5 rounded-full bg-emerald-500/70" />
                <span className="ml-2 font-mono">onespace.ai/workspace — Project: Core API</span>
              </div>
              <Badge variant="success">Shared Context Active</Badge>
            </div>
            <div className="grid gap-4 md:grid-cols-3">
              <Card className="bg-[var(--bg)] space-y-2">
                <div className="flex items-center gap-2 text-sm font-semibold">
                  <Layers className="h-4 w-4 text-[var(--accent)]" />
                  1. Project Context Engine
                </div>
                <p className="text-xs text-[var(--fg-muted)]">
                  User-approved instructions, pinned architecture decisions, and relevant code
                  files are assembled within each destination model&apos;s token budget.
                </p>
              </Card>
              <Card className="bg-[var(--bg)] space-y-2">
                <div className="flex items-center gap-2 text-sm font-semibold">
                  <RefreshCw className="h-4 w-4 text-blue-400" />
                  2. Intelligent Model Router
                </div>
                <p className="text-xs text-[var(--fg-muted)]">
                  Switch manually between GPT-4o, Gemini 2.5 Pro, and Claude Sonnet 4—or enable
                  assisted fallback on rate limits and outages.
                </p>
              </Card>
              <Card className="bg-[var(--bg)] space-y-2">
                <div className="flex items-center gap-2 text-sm font-semibold">
                  <Code2 className="h-4 w-4 text-emerald-400" />
                  3. Monaco Coding Workspace
                </div>
                <p className="text-xs text-[var(--fg-muted)]">
                  Edit project files in the browser, request AI refactors, inspect unified diffs,
                  and explicitly accept or reject every change.
                </p>
              </Card>
            </div>
          </div>
        </section>

        {/* Core Capabilities Grid */}
        <section className="border-t border-[var(--border)] bg-[var(--surface)]/50 py-20">
          <div className="mx-auto max-w-6xl px-4 sm:px-6">
            <div className="mb-12 max-w-2xl">
              <h2 className="text-2xl font-bold tracking-tight sm:text-3xl">
                Built around project ownership, not provider lock-in
              </h2>
              <p className="mt-2 text-sm text-[var(--fg-muted)]">
                Your projects belong to OneSpace AI. Every model reads from the same source of truth.
              </p>
            </div>
            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {[
                {
                  icon: Cpu,
                  title: "Multi-Provider Hub",
                  desc: "Connect OpenAI, Google Gemini, and Anthropic Claude using encrypted API keys with live validation.",
                },
                {
                  icon: GitBranch,
                  title: "Shared Project Context",
                  desc: "Conversations, files, instructions, and decisions remain intact when you switch models.",
                },
                {
                  icon: RefreshCw,
                  title: "Controlled Fallback",
                  desc: "Automatic fallback triggers only on rate limits, outages, or network errors—never silently on bad keys.",
                },
                {
                  icon: Code2,
                  title: "Browser AI IDE",
                  desc: "Monaco Editor with file tree, AI code proposals, unified diff viewer, and accept/reject controls.",
                },
                {
                  icon: BarChart3,
                  title: "Transparent Usage Ledger",
                  desc: "Track input/output tokens and estimated costs per provider and model without fabricated quotas.",
                },
                {
                  icon: ShieldCheck,
                  title: "Security & Isolation",
                  desc: "Fernet-encrypted credentials at rest, HttpOnly session cookies, and strict per-user data isolation.",
                },
              ].map((item) => (
                <Card key={item.title} className="space-y-2.5">
                  <item.icon className="h-5 w-5 text-[var(--accent)]" />
                  <h3 className="text-sm font-semibold">{item.title}</h3>
                  <p className="text-xs leading-relaxed text-[var(--fg-muted)]">{item.desc}</p>
                </Card>
              ))}
            </div>
          </div>
        </section>

        {/* Security & Pricing Preview */}
        <section className="mx-auto max-w-6xl px-4 py-20 sm:px-6">
          <div className="grid gap-8 md:grid-cols-2 items-center">
            <div className="space-y-4">
              <Badge variant="default">
                <Lock className="h-3 w-3" /> Bring Your Own Key (BYOK)
              </Badge>
              <h2 className="text-2xl font-bold tracking-tight sm:text-3xl">
                Transparent by design
              </h2>
              <p className="text-sm text-[var(--fg-muted)] leading-relaxed">
                OneSpace AI never exposes your provider API keys to the browser or stores them in
                plaintext. Keys are encrypted server-side and used solely to dispatch requests you
                initiate.
              </p>
              <div className="flex gap-3 pt-2">
                <Link href="/pricing">
                  <Button variant="outline">View Plans</Button>
                </Link>
                <Link href="/privacy">
                  <Button variant="ghost">Security Details</Button>
                </Link>
              </div>
            </div>
            <Card className="space-y-3">
              <h3 className="text-sm font-semibold">Frequently Asked Questions</h3>
              <div className="space-y-3 text-xs text-[var(--fg-muted)]">
                <div>
                  <p className="font-medium text-[var(--fg)]">
                    Do consumer subscriptions (ChatGPT Plus / Gemini Advanced) work?
                  </p>
                  <p className="mt-0.5">
                    No. OneSpace AI connects through official developer API keys from OpenAI,
                    Google AI Studio, and Anthropic Console, respecting all provider terms.
                  </p>
                </div>
                <div>
                  <p className="font-medium text-[var(--fg)]">
                    Are my API keys visible in the frontend?
                  </p>
                  <p className="mt-0.5">
                    Never. Keys are encrypted with Fernet at rest and only masked previews (e.g.,
                    sk-p...1234) are returned to the UI.
                  </p>
                </div>
                <div>
                  <p className="font-medium text-[var(--fg)]">
                    What happens if a provider rate-limits my request?
                  </p>
                  <p className="mt-0.5">
                    If automatic fallback is enabled, OneSpace AI routes the request to your next
                    configured compatible provider and notifies you immediately.
                  </p>
                </div>
              </div>
            </Card>
          </div>
        </section>
      </main>

      <PublicFooter />
    </div>
  );
}
