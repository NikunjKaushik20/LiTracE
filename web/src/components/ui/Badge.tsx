import type { ConfidenceLabel } from "@/lib/types";

const CONFIDENCE_STYLES: Record<ConfidenceLabel, string> = {
  high: "bg-success-dim text-success border-success/30",
  moderate: "bg-accent-dim/40 text-accent border-accent-dim",
  low: "bg-danger-dim text-danger border-danger/30",
  "insufficient-evidence": "bg-neutral-dim text-neutral border-neutral/20",
};

export function ConfidenceBadge({ label }: { label: ConfidenceLabel }) {
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${CONFIDENCE_STYLES[label]}`}
    >
      {label}
    </span>
  );
}

export function Badge({
  children,
  tone = "neutral",
}: {
  children: React.ReactNode;
  tone?: "success" | "danger" | "neutral" | "accent";
}) {
  const styles = {
    success: "bg-success-dim text-success border-success/30",
    danger: "bg-danger-dim text-danger border-danger/30",
    neutral: "bg-neutral-dim text-neutral border-neutral/20",
    accent: "bg-accent-dim/40 text-accent border-accent-dim",
  }[tone];

  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${styles}`}>
      {children}
    </span>
  );
}
