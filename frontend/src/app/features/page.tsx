import Link from "next/link";
import { CheckCircle2 } from "lucide-react";
import { PublicFooter, PublicNavbar } from "@/components/layout/PublicShell";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";

export default function FeaturesPage() {
  const sections = [
    {
      title: "Universal Provider Integration",
      points: [
        "Official adapters for OpenAI, Google Gemini, and Anthropic Claude",
        "Live API key validation and model discovery",
        "Encrypted credential storage—never returned to browser storage",
        "Clear labeling of API-connected vs. future local/OAuth providers",
      ],
    },
    {
      title: "Project Context Engine",
      points: [
        "Token-budgeted context assembly across model switches",
        "Distinct layers: user-approved instructions, pinned decisions, files, and history",
        "Never silently overwrites user instructions with generated summaries",
      ],
    },
    {
      title: "Intelligent Model Router & Usage",
      points: [
        "Manual model selection or assisted automatic fallback",
        "Rate-limit, quota, and outage detection with immediate user notification",
        "Transparent ledger distinguishing provider-reported vs. estimated costs",
      ],
    },
    {
      title: "Browser-Based AI Coding Workspace",
      points: [
        "Monaco Editor with syntax highlighting and project file tree",
        "AI-generated code modification proposals with unified diff viewer",
        "Explicit accept/reject workflow with modification history",
      ],
    },
  ];

  return (
    <div className="min-h-screen flex flex-col">
      <PublicNavbar />
      <main className="mx-auto max-w-5xl flex-1 px-4 py-16 sm:px-6">
        <div className="mb-12 space-y-3">
          <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">
            Platform Features
          </h1>
          <p className="text-sm text-[var(--fg-muted)] max-w-2xl">
            Every subsystem in OneSpace AI is engineered for multi-model continuity, cost
            transparency, and secure developer workflows.
          </p>
        </div>

        <div className="grid gap-6 md:grid-cols-2">
          {sections.map((sec) => (
            <Card key={sec.title} className="space-y-4">
              <h2 className="text-lg font-semibold">{sec.title}</h2>
              <ul className="space-y-2.5">
                {sec.points.map((pt) => (
                  <li key={pt} className="flex items-start gap-2 text-xs text-[var(--fg-muted)]">
                    <CheckCircle2 className="h-4 w-4 shrink-0 text-[var(--accent)] mt-0.5" />
                    <span>{pt}</span>
                  </li>
                ))}
              </ul>
            </Card>
          ))}
        </div>

        <div className="mt-12 text-center">
          <Link href="/signin?mode=register">
            <Button size="lg">Get Started in OneSpace AI</Button>
          </Link>
        </div>
      </main>
      <PublicFooter />
    </div>
  );
}
