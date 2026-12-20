"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Activity } from "lucide-react";
import { apiFetch, setAuthToken } from "@/lib/api";

function OAuthCallbackHandler() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [statusText, setStatusText] = useState("Completing Google sign-in...");

  useEffect(() => {
    const code = searchParams.get("code");
    const error = searchParams.get("error");

    if (error) {
      router.replace(`/signin?error=${encodeURIComponent(error)}`);
      return;
    }

    if (!code) {
      router.replace("/signin?error=google_auth_failed");
      return;
    }

    apiFetch<{ user: unknown; access_token?: string }>("/auth/oauth/exchange", {
      method: "POST",
      body: JSON.stringify({ code }),
    })
      .then((res) => {
        if (res.access_token) {
          setAuthToken(res.access_token);
        }
        router.replace("/dashboard");
      })
      .catch(() => {
        setStatusText("Sign-in failed. Redirecting...");
        router.replace("/signin?error=google_token_error");
      });
  }, [router, searchParams]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-[var(--bg)] text-sm text-[var(--fg-muted)]">
      <Activity className="h-4 w-4 animate-spin mr-2" />
      <span>{statusText}</span>
    </div>
  );
}

export default function OAuthCallbackPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen flex items-center justify-center bg-[var(--bg)] text-sm text-[var(--fg-muted)]">
          <Activity className="h-4 w-4 animate-spin mr-2" />
          <span>Completing Google sign-in...</span>
        </div>
      }
    >
      <OAuthCallbackHandler />
    </Suspense>
  );
}
