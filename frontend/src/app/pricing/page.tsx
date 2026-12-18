import Link from "next/link";
import { Check } from "lucide-react";
import { PublicFooter, PublicNavbar } from "@/components/layout/PublicShell";
import { Badge, Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";

export default function PricingPage() {
  const tiers = [
    {
      name: "Community / Self-Hosted",
      price: "$0",
      period: "Bring Your Own API Keys",
      badge: "Available Now",
      features: [
        "Unlimited local projects & conversations",
        "OpenAI, Google Gemini & Anthropic Claude adapters",
        "Cross-model Project Context Engine",
        "Monaco Coding Workspace with Diff Review",
        "Token & Estimated Cost Analytics",
      ],
      cta: "Launch Workspace",
    },
    {
      name: "Pro Cloud (Planned)",
      price: "TBD",
      period: "Managed hosting & team sync",
      badge: "Roadmap",
      features: [
        "Managed PostgreSQL & encrypted vault",
        "Shared team project memberships",
        "Custom model pricing overrides",
        "Audit log exports & priority support",
      ],
      cta: "Try Self-Hosted MVP",
    },
  ];

  return (
    <div className="min-h-screen flex flex-col">
      <PublicNavbar />
      <main className="mx-auto max-w-5xl flex-1 px-4 py-16 sm:px-6">
        <div className="mb-12 text-center space-y-3">
          <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">
            Simple, Transparent Pricing
          </h1>
          <p className="text-sm text-[var(--fg-muted)] max-w-xl mx-auto">
            You pay your AI providers directly via your own API keys. OneSpace AI tracks estimated
            expenditure transparently without hidden markups.
          </p>
        </div>

        <div className="grid gap-6 md:grid-cols-2">
          {tiers.map((t) => (
            <Card key={t.name} className="flex flex-col justify-between space-y-6">
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="text-lg font-semibold">{t.name}</h2>
                  <Badge variant={t.badge === "Available Now" ? "success" : "default"}>
                    {t.badge}
                  </Badge>
                </div>
                <div>
                  <span className="text-3xl font-bold">{t.price}</span>
                  <span className="ml-2 text-xs text-[var(--fg-muted)]">{t.period}</span>
                </div>
                <ul className="space-y-2.5 pt-2">
                  {t.features.map((f) => (
                    <li key={f} className="flex items-center gap-2 text-xs text-[var(--fg-muted)]">
                      <Check className="h-4 w-4 text-[var(--accent)]" />
                      <span>{f}</span>
                    </li>
                  ))}
                </ul>
              </div>
              <Link href="/signin?mode=register">
                <Button className="w-full">{t.cta}</Button>
              </Link>
            </Card>
          ))}
        </div>
      </main>
      <PublicFooter />
    </div>
  );
}
