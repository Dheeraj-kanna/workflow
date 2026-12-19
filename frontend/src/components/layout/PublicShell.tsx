"use client";

import React from "react";
import Link from "next/link";
import Image from "next/image";
import { Moon, Sun } from "lucide-react";
import { useWorkspaceStore } from "@/store/workspace";
import { Button } from "@/components/ui/Button";

export function PublicNavbar() {
  const { theme, toggleTheme } = useWorkspaceStore();

  return (
    <header className="sticky top-0 z-40 border-b border-[var(--border)] bg-[var(--bg)]/85 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
        <Link href="/" className="flex items-center gap-2.5 font-semibold tracking-tight">
          <Image
            src="/logo.png"
            alt="workflow logo"
            width={32}
            height={32}
            className="h-8 w-8 rounded-lg object-cover"
          />
          <span className="text-base">workflow</span>
        </Link>

        <nav className="hidden items-center gap-6 text-sm text-[var(--fg-muted)] md:flex">
          <Link href="/features" className="hover:text-[var(--fg)] transition-colors">
            Features
          </Link>
          <Link href="/pricing" className="hover:text-[var(--fg)] transition-colors">
            Pricing
          </Link>
          <Link href="/privacy" className="hover:text-[var(--fg)] transition-colors">
            Security & Privacy
          </Link>
        </nav>

        <div className="flex items-center gap-2">
          <button
            onClick={toggleTheme}
            aria-label="Toggle theme"
            className="rounded-lg p-2 text-[var(--fg-muted)] hover:bg-[var(--surface-elevated)] hover:text-[var(--fg)] cursor-pointer"
          >
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
          <Link href="/signin">
            <Button variant="secondary" size="sm">
              Sign in
            </Button>
          </Link>
          <Link href="/signin?mode=register">
            <Button size="sm">Open Workspace</Button>
          </Link>
        </div>
      </div>
    </header>
  );
}

export function PublicFooter() {
  return (
    <footer className="border-t border-[var(--border)] bg-[var(--surface)] py-12">
      <div className="mx-auto flex max-w-6xl flex-col justify-between gap-8 px-4 sm:flex-row sm:px-6">
        <div className="space-y-2">
          <div className="flex items-center gap-2 font-semibold">
            <Image
              src="/logo.png"
              alt="workflow logo"
              width={20}
              height={20}
              className="h-5 w-5 rounded object-cover"
            />
            <span>workflow</span>
          </div>
          <p className="text-xs text-[var(--fg-muted)]">
            Every AI. One Workspace. Bring your own API keys with full project ownership.
          </p>
        </div>
        <div className="flex flex-wrap gap-8 text-xs text-[var(--fg-muted)]">
          <div className="space-y-2">
            <p className="font-semibold text-[var(--fg)]">Product</p>
            <div className="flex flex-col gap-1.5">
              <Link href="/features" className="hover:text-[var(--fg)]">Features</Link>
              <Link href="/pricing" className="hover:text-[var(--fg)]">Pricing</Link>
              <Link href="/signin" className="hover:text-[var(--fg)]">Sign in</Link>
            </div>
          </div>
          <div className="space-y-2">
            <p className="font-semibold text-[var(--fg)]">Legal</p>
            <div className="flex flex-col gap-1.5">
              <Link href="/privacy" className="hover:text-[var(--fg)]">Privacy Policy</Link>
              <Link href="/terms" className="hover:text-[var(--fg)]">Terms of Service</Link>
            </div>
          </div>
        </div>
      </div>
    </footer>
  );
}
