import React from "react";
import { cn } from "@/lib/utils";

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "ghost" | "danger" | "outline";
  size?: "sm" | "md" | "lg";
}

export function Button({
  className,
  variant = "primary",
  size = "md",
  ...props
}: ButtonProps) {
  const variants = {
    primary:
      "bg-[var(--accent)] text-[var(--accent-fg)] hover:opacity-90 shadow-sm",
    secondary:
      "bg-[var(--surface-elevated)] text-[var(--fg)] border border-[var(--border)] hover:bg-[var(--border)]/50",
    outline:
      "bg-transparent text-[var(--fg)] border border-[var(--border)] hover:bg-[var(--surface-elevated)]",
    ghost:
      "bg-transparent text-[var(--fg-muted)] hover:text-[var(--fg)] hover:bg-[var(--surface-elevated)]",
    danger:
      "bg-red-600/90 text-white hover:bg-red-600",
  };
  const sizes = {
    sm: "h-8 px-3 text-xs rounded-md",
    md: "h-9 px-4 text-sm rounded-lg",
    lg: "h-11 px-6 text-sm rounded-lg",
  };
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center gap-2 font-medium transition-colors cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed",
        variants[variant],
        sizes[size],
        className
      )}
      {...props}
    />
  );
}
