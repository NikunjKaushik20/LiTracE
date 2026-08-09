"use client";

import { ButtonHTMLAttributes } from "react";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "ghost";
}

export function Button({ variant = "primary", className = "", ...props }: ButtonProps) {
  const base =
    "inline-flex items-center justify-center gap-2 rounded-lg px-5 py-2.5 text-sm font-medium " +
    "transition-all duration-200 disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer";

  const styles =
    variant === "primary"
      ? "bg-accent text-bg hover:bg-accent-hover hover:shadow-[0_0_24px_-4px_var(--accent)] active:scale-[0.98]"
      : "border border-border text-text hover:border-accent-dim hover:bg-surface-hover active:scale-[0.98]";

  return <button className={`${base} ${styles} ${className}`} {...props} />;
}
