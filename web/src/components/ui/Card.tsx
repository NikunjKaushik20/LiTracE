"use client";

import { HTMLAttributes } from "react";

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  hoverable?: boolean;
  selected?: boolean;
}

export function Card({ hoverable = false, selected = false, className = "", onClick, ...props }: CardProps) {
  const base = "rounded-xl border bg-surface p-5 transition-all duration-200";
  const border = selected ? "border-accent shadow-[0_0_0_1px_var(--accent)]" : "border-border";
  const hover = hoverable
    ? " hover:border-accent-dim hover:bg-surface-hover hover:-translate-y-0.5 hover:shadow-[0_8px_30px_-12px_rgba(0,0,0,0.6)] cursor-pointer"
    : "";

  // A clickable card must be reachable and operable via keyboard/screen reader,
  // not just mouse — plain onClick on a <div> is invisible to both.
  const interactiveProps = onClick
    ? {
        role: "button" as const,
        tabIndex: 0,
        "aria-pressed": selected,
        onClick,
        onKeyDown: (e: React.KeyboardEvent<HTMLDivElement>) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            (onClick as unknown as (e: React.KeyboardEvent<HTMLDivElement>) => void)(e);
          }
        },
      }
    : {};

  return <div className={`${base} ${border}${hover} ${className}`} {...interactiveProps} {...props} />;
}
