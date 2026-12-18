import { PublicFooter, PublicNavbar } from "@/components/layout/PublicShell";

export default function TermsPage() {
  return (
    <div className="min-h-screen flex flex-col">
      <PublicNavbar />
      <main className="mx-auto max-w-3xl flex-1 px-4 py-16 sm:px-6 space-y-6">
        <h1 className="text-3xl font-bold tracking-tight">Terms of Service</h1>
        <section className="space-y-2 text-sm text-[var(--fg-muted)]">
          <h2 className="text-base font-semibold text-[var(--fg)]">1. Official Provider APIs</h2>
          <p>
            You agree to connect AI providers solely through official API keys or authorized
            third-party OAuth integrations, and to comply with each provider&apos;s acceptable use
            policies.
          </p>
        </section>
        <section className="space-y-2 text-sm text-[var(--fg-muted)]">
          <h2 className="text-base font-semibold text-[var(--fg)]">2. Usage & Cost Estimates</h2>
          <p>
            Cost figures displayed in OneSpace AI are estimates derived from configured model
            pricing tables. Always verify final billing directly in your provider console.
          </p>
        </section>
      </main>
      <PublicFooter />
    </div>
  );
}
