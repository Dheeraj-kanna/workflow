"use client";

import React, { Suspense, useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import Script from "next/script";
import { useRouter, useSearchParams } from "next/navigation";
import { ShieldAlert } from "lucide-react";
import { API_BASE, apiFetch, setAuthToken } from "@/lib/api";
import { Button } from "@/components/ui/Button";
import { Card, Input } from "@/components/ui/Card";
import { useWorkspaceStore } from "@/store/workspace";

interface GoogleAccountsId {
  initialize: (config: {
    client_id: string;
    callback: (response: { credential?: string }) => void;
    auto_select?: boolean;
  }) => void;
  renderButton: (
    parent: HTMLElement,
    options: {
      theme?: "outline" | "filled_blue" | "filled_black";
      size?: "large" | "medium" | "small";
      text?: "signin_with" | "signup_with" | "continue_with" | "signin";
      shape?: "rectangular" | "pill" | "circle" | "square";
      width?: number;
      logo_alignment?: "left" | "center";
    }
  ) => void;
}

declare global {
  interface Window {
    google?: {
      accounts?: {
        id?: GoogleAccountsId;
      };
    };
  }
}

const ERROR_MESSAGES: Record<string, string> = {
  google_auth_failed: "Google sign-in was cancelled or failed. Please try again.",
  invalid_oauth_state: "Your sign-in session expired. Please try again.",
  google_token_error: "Could not exchange Google authorization code. Please try again.",
  google_userinfo_error: "Could not retrieve your Google profile. Please try again.",
  google_email_unverified: "Your Google account email is not verified.",
  account_inactive: "This account has been deactivated.",
};

interface AuthConfigResponse {
  google_oauth_enabled: boolean;
  google_redirect_enabled?: boolean;
  google_client_id?: string | null;
  dev_auth_enabled: boolean;
}

interface AuthResponse {
  user: unknown;
  access_token?: string;
}

function SignInForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const initialMode = searchParams.get("mode") === "register" ? "register" : "login";
  const theme = useWorkspaceStore((s) => s.theme);

  const [mode, setMode] = useState<"login" | "register">(initialMode);
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const rawError = searchParams.get("error");
  const [error, setError] = useState<string | null>(
    rawError ? ERROR_MESSAGES[rawError] || rawError : null
  );
  const [loading, setLoading] = useState(false);
  const [googleLoading, setGoogleLoading] = useState(false);
  const [gsiReady, setGsiReady] = useState(false);
  const [authConfig, setAuthConfig] = useState<AuthConfigResponse | null>(null);
  const googleBtnRef = useRef<HTMLDivElement | null>(null);

  const googleClientId =
    process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID?.trim() || authConfig?.google_client_id || "";

  // Persistent login: if already authenticated, go straight to dashboard
  useEffect(() => {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 5000);
    apiFetch("/auth/me", { signal: controller.signal })
      .then(() => router.replace("/dashboard"))
      .catch(() => {
        // Not signed in yet or backend warming up
      })
      .finally(() => clearTimeout(timer));
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [router]);

  useEffect(() => {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 6000);
    apiFetch<AuthConfigResponse>("/auth/config", { signal: controller.signal })
      .then(setAuthConfig)
      .catch(() =>
        setAuthConfig({
          google_oauth_enabled: Boolean(process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID),
          google_redirect_enabled: true,
          google_client_id: process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID || null,
          dev_auth_enabled: true,
        })
      )
      .finally(() => clearTimeout(timer));
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, []);

  const handleGoogleCredential = useCallback(
    async (response: { credential?: string }) => {
      if (!response?.credential) {
        setError("Google did not return a valid credential. Please try again.");
        return;
      }
      setError(null);
      setGoogleLoading(true);
      try {
        const res = await apiFetch<AuthResponse>("/auth/google", {
          method: "POST",
          body: JSON.stringify({ credential: response.credential }),
        });
        if (res.access_token) {
          setAuthToken(res.access_token);
        }
        router.push("/dashboard");
      } catch (err) {
        setError(err instanceof Error ? err.message : "Google sign-in failed.");
      } finally {
        setGoogleLoading(false);
      }
    },
    [router]
  );

  useEffect(() => {
    if (typeof window !== "undefined" && window.google?.accounts?.id) {
      setGsiReady(true);
    }
  }, []);

  useEffect(() => {
    const gsi = window.google?.accounts?.id;
    const container = googleBtnRef.current;
    if (!gsiReady || !gsi || !container || !googleClientId) return;

    container.innerHTML = "";
    gsi.initialize({
      client_id: googleClientId,
      callback: handleGoogleCredential,
    });
    const width = Math.min(Math.max(container.offsetWidth || 360, 220), 400);
    gsi.renderButton(container, {
      theme: theme === "dark" ? "filled_black" : "outline",
      size: "large",
      text: mode === "register" ? "signup_with" : "continue_with",
      shape: "rectangular",
      width,
      logo_alignment: "center",
    });
  }, [gsiReady, googleClientId, handleGoogleCredential, mode, theme]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const endpoint = mode === "register" ? "/auth/register" : "/auth/login";
      const body = mode === "register" ? { email, name, password } : { email, password };
      const res = await apiFetch<AuthResponse>(endpoint, {
        method: "POST",
        body: JSON.stringify(body),
      });
      if (res.access_token) {
        setAuthToken(res.access_token);
      }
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
          {googleClientId ? (
            <>
              <Script
                src="https://accounts.google.com/gsi/client"
                strategy="afterInteractive"
                onLoad={() => setGsiReady(true)}
                onReady={() => setGsiReady(true)}
              />
              <div className="flex flex-col items-center gap-2">
                <div
                  ref={googleBtnRef}
                  className={gsiReady ? "w-full flex justify-center min-h-[40px]" : "hidden"}
                  aria-label="Continue with Google"
                />
                {!gsiReady && (
                  <a
                    href={
                      authConfig?.google_redirect_enabled !== false
                        ? `${API_BASE}/api/v1/auth/google/login`
                        : "#"
                    }
                    className="block w-full"
                  >
                    <Button variant="secondary" className="w-full" type="button">
                      <svg className="h-4 w-4" viewBox="0 0 24 24" aria-hidden="true">
                        <path
                          fill="currentColor"
                          d="M21.35 11.1h-9.17v2.73h6.51c-.33 3.81-3.5 5.44-6.5 5.44C8.36 19.27 5 16.25 5 12c0-4.1 3.2-7.27 7.2-7.27 3.09 0 4.9 1.97 4.9 1.97L19 4.72S16.56 2 12.1 2C6.42 2 2.03 6.8 2.03 12c0 5.05 4.13 10 10.22 10 5.35 0 9.25-3.67 9.25-9.09 0-1.15-.15-1.81-.15-1.81Z"
                        />
                      </svg>
                      Continue with Google
                    </Button>
                  </a>
                )}
                {googleLoading && (
                  <p className="text-xs text-[var(--fg-muted)]">Verifying Google account...</p>
                )}
              </div>
            </>
          ) : authConfig === null || authConfig.google_redirect_enabled ? (
            <a href={`${API_BASE}/api/v1/auth/google/login`} className="block">
              <Button variant="secondary" className="w-full" type="button">
                <svg className="h-4 w-4" viewBox="0 0 24 24" aria-hidden="true">
                  <path
                    fill="currentColor"
                    d="M21.35 11.1h-9.17v2.73h6.51c-.33 3.81-3.5 5.44-6.5 5.44C8.36 19.27 5 16.25 5 12c0-4.1 3.2-7.27 7.2-7.27 3.09 0 4.9 1.97 4.9 1.97L19 4.72S16.56 2 12.1 2C6.42 2 2.03 6.8 2.03 12c0 5.05 4.13 10 10.22 10 5.35 0 9.25-3.67 9.25-9.09 0-1.15-.15-1.81-.15-1.81Z"
                  />
                </svg>
                Continue with Google
              </Button>
            </a>
          ) : (
            <div className="rounded-lg border border-[var(--border)] bg-[var(--bg)] p-3 text-xs text-[var(--fg-muted)]">
              <p className="font-medium text-[var(--fg)]">Google OAuth (Unconfigured)</p>
              <p className="mt-0.5">
                Set <code className="font-mono">NEXT_PUBLIC_GOOGLE_CLIENT_ID</code> in frontend
                and <code className="font-mono">GOOGLE_CLIENT_ID</code> in backend to enable
                Google Sign-In.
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
