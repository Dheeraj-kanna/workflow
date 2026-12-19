"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { useRouter, useSearchParams } from "next/navigation";
import { ShieldAlert } from "lucide-react";
import { API_BASE, apiFetch } from "@/lib/api";
import { Button } from "@/components/ui/Button";
import { Card, Input } from "@/components/ui/Card";

function SignInForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const initialMode = searchParams.get("mode") === "register" ? "register" : "login";

  const [mode, setMode] = useState<"login" | "register">(initialMode);
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(searchParams.get("error"));
  const [loading, setLoading] = useState(false);
  const [authConfig, setAuthConfig] = useState<{
    google_oauth_enabled: boolean;
    dev_auth_enabled: boolean;
  } | null>(null);

  useEffect(() => {
    apiFetch<{ google_oauth_enabled: boolean; dev_auth_enabled: boolean }>("/auth/config")
      .then(setAuthConfig)
      .catch(() => setAuthConfig({ google_oauth_enabled: false, dev_auth_enabled: true }));
  }, []);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const endpoint = mode === "register" ? "/auth/register" : "/auth/login";
      const body = mode === "register" ? { email, name, password } : { email, password };
      await apiFetch(endpoint, { method: "POST", body: JSON.stringify(body) });
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex flex-col items-center justify-center px-4 py-12">
      <Link href="/" className="mb-8 flex items-center gap-2.5 font-semibold">
        <Image
          src="/logo.png"
          alt="workflow logo"
          width={36}
          height={36}
          className="h-9 w-9 rounded-lg object-cover"
        />
        <span className="text-lg">workflow</span>
      </Link>

      <Card className="w-full max-w-md space-y-6">
        <div className="space-y-1 text-center">
          <h1 className="text-xl font-semibold">
            {mode === "register" ? "Create your workspace" : "Sign in to workflow"}
          </h1>
          <p className="text-xs text-[var(--fg-muted)]">
            Every AI. One Workspace.
          </p>
        </div>

        {error && (
          <div className="flex items-start gap-2 rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-xs text-red-400">
            <ShieldAlert className="h-4 w-4 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        {/* Google OAuth Button */}
        <div>
          {authConfig?.google_oauth_enabled ? (
            <a href={`${API_BASE}/api/v1/auth/google/login`} className="block">
              <Button variant="secondary" className="w-full" type="button">
                Continue with Google
              </Button>
            </a>
          ) : (
            <div className="rounded-lg border border-[var(--border)] bg-[var(--bg)] p-3 text-xs text-[var(--fg-muted)]">
              <p className="font-medium text-[var(--fg)]">Google OAuth (Unconfigured)</p>
              <p className="mt-0.5">
                Set <code className="font-mono">GOOGLE_CLIENT_ID</code> and{" "}
                <code className="font-mono">GOOGLE_CLIENT_SECRET</code> in backend{" "}
                <code className="font-mono">.env</code> to enable Google Sign-In.
              </p>
            </div>
          )}
        </div>

        {authConfig?.dev_auth_enabled !== false && (
          <>
            <div className="relative flex items-center justify-center">
              <span className="border-t border-[var(--border)] w-full" />
              <span className="bg-[var(--surface)] px-3 text-[11px] uppercase tracking-wider text-[var(--fg-muted)]">
                Local Account
              </span>
              <span className="border-t border-[var(--border)] w-full" />
            </div>

            <form onSubmit={handleSubmit} className="space-y-4">
              {mode === "register" && (
                <div className="space-y-1.5">
                  <label className="text-xs font-medium">Name</label>
                  <Input
                    required
                    placeholder="Alex Rivera"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                  />
                </div>
              )}
              <div className="space-y-1.5">
                <label className="text-xs font-medium">Email</label>
                <Input
                  type="email"
                  required
                  placeholder="you@example.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-xs font-medium">Password</label>
                <Input
                  type="password"
                  required
                  minLength={8}
                  placeholder="Minimum 8 characters"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
              </div>
              <Button type="submit" className="w-full" disabled={loading}>
                {loading
                  ? "Please wait..."
                  : mode === "register"
                  ? "Create Account"
                  : "Sign In"}
              </Button>
            </form>

            <p className="text-center text-xs text-[var(--fg-muted)]">
              {mode === "register" ? (
                <>
                  Already have an account?{" "}
                  <button
                    type="button"
                    onClick={() => setMode("login")}
                    className="text-[var(--accent)] hover:underline cursor-pointer"
                  >
                    Sign in
                  </button>
                </>
              ) : (
                <>
                  New to workflow?{" "}
                  <button
                    type="button"
                    onClick={() => setMode("register")}
                    className="text-[var(--accent)] hover:underline cursor-pointer"
                  >
                    Create an account
                  </button>
                </>
              )}
            </p>
          </>
        )}
      </Card>
    </div>
  );
}

export default function SignInPage() {
  return (
    <Suspense fallback={<div className="min-h-screen" />}>
      <SignInForm />
    </Suspense>
  );
}
