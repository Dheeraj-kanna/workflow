import { PublicFooter, PublicNavbar } from "@/components/layout/PublicShell";

export default function PrivacyPage() {
  return (
    <div className="min-h-screen flex flex-col">
      <PublicNavbar />
      <main className="mx-auto max-w-3xl flex-1 px-4 py-16 sm:px-6 space-y-6">
        <h1 className="text-3xl font-bold tracking-tight">Privacy & Security Policy</h1>
        <p className="text-sm text-[var(--fg-muted)]">
          OneSpace AI is designed with strict data isolation and server-side credential protection.
        </p>
        <section className="space-y-2 text-sm text-[var(--fg-muted)]">
          <h2 className="text-base font-semibold text-[var(--fg)]">1. API Key Protection</h2>
          <p>
            Provider API keys (OpenAI, Google Gemini, Anthropic Claude) are encrypted at rest using
            Fernet symmetric encryption and are never returned in API responses, logs, or browser
            storage.
          </p>
        </section>
        <section className="space-y-2 text-sm text-[var(--fg-muted)]">
          <h2 className="text-base font-semibold text-[var(--fg)]">2. User Data Isolation</h2>
          <p>
            Every project, conversation, file, instruction, and usage record is strictly scoped to
            the authenticated user account. Cross-user access is blocked at the API layer.
          </p>
        </section>
        <section className="space-y-2 text-sm text-[var(--fg-muted)]">
          <h2 className="text-base font-semibold text-[var(--fg)]">3. Third-Party AI Providers</h2>
          <p>
            Prompts and selected project context are transmitted only to the AI provider you
            choose (or your configured fallback provider) using your own API credentials.
          </p>
        </section>
      </main>
      <PublicFooter />
    </div>
  );
}
