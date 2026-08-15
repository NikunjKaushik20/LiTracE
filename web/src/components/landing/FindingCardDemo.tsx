import { Badge, ConfidenceBadge } from "../ui/Badge";

/** A representative example of real product output — not a mockup screenshot,
    the actual card shape the report view renders, so the landing page shows
    rather than claims. */
export function FindingCardDemo() {
  return (
    <div className="relative">
      <div
        aria-hidden="true"
        className="absolute -bottom-3 -right-3 h-full w-full rounded-2xl border border-border-muted bg-surface-strong"
      />
      <div className="relative rounded-2xl border border-border bg-surface p-6 shadow-[var(--shadow-2)]">
        <div className="flex items-center justify-between">
          <p className="font-mono text-[11px] uppercase tracking-wide text-text-faint">Example finding</p>
          <ConfidenceBadge label="high" />
        </div>

        <p className="mt-4 text-[15px] leading-relaxed text-text">
          Cooperative reputation updates converge faster under partial observability
          than under full network visibility.
        </p>

        <blockquote className="mt-4 border-l-2 border-accent-dim pl-3 text-[13px] italic leading-relaxed text-text-muted">
          &ldquo;...convergence time dropped by roughly 40% when agents observed only
          their direct neighbors...&rdquo; — Chen et al., 2024, §4.2
        </blockquote>

        <div className="mt-5 flex flex-wrap items-center gap-2 border-t border-border-muted pt-4">
          <Badge tone="success">12 supporting</Badge>
          <Badge tone="danger">contradicted by Alvarez, 2023</Badge>
        </div>
      </div>
    </div>
  );
}
