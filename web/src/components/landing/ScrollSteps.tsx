"use client";

import { useEffect, useRef, useState } from "react";
import { Reveal } from "../ui/Reveal";
import { ConfidenceBadge } from "../ui/Badge";

const STEPS = [
  {
    title: "Enter a topic",
    body: "Anything from a narrow mechanism to a broad field — a panel of subject specialists is assembled for it before anything else runs.",
  },
  {
    title: "Pick a direction",
    body: "Several candidate research directions come back, each with a strengths/weaknesses analysis grounded in a real, live literature scan.",
  },
  {
    title: "Choose a mode",
    body: "Study mode for a structured literature review, or Paper mode for a fully drafted, honestly-labeled research proposal.",
  },
  {
    title: "Watch it run, live",
    body: "Search results landing, findings counting up, contradictions and consensus shifts highlighted the moment they're detected.",
  },
  {
    title: "Get the honest output",
    body: "Confidence-scored findings and a real bibliography — plus, in Paper mode, a compiled PDF that never claims a result it doesn't have.",
  },
];

function FrameChrome({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex h-full w-full flex-col rounded-2xl border border-border bg-surface shadow-[var(--shadow-2)]">
      <div className="flex items-center gap-1.5 border-b border-border-muted px-4 py-3">
        <span className="h-2 w-2 rounded-full bg-neutral-dim" />
        <span className="h-2 w-2 rounded-full bg-neutral-dim" />
        <span className="h-2 w-2 rounded-full bg-neutral-dim" />
      </div>
      <div className="flex flex-1 flex-col justify-center p-8">{children}</div>
    </div>
  );
}

function TopicVisual() {
  return (
    <FrameChrome>
      <div className="mx-auto w-full max-w-xs rounded-lg border border-border bg-bg-raised px-4 py-3">
        <span className="text-sm text-text-muted">trust and reputation in</span>
        <span className="ml-0.5 inline-block h-4 w-0.5 animate-pulse bg-accent align-middle" />
      </div>
      <div className="mx-auto mt-3 flex max-w-xs flex-wrap gap-2">
        {["hallucination detection", "fasting & CVD risk"].map((t) => (
          <span key={t} className="rounded-full border border-border-muted px-2.5 py-1 text-[11px] text-text-faint">
            {t}
          </span>
        ))}
      </div>
    </FrameChrome>
  );
}

function DirectionsVisual() {
  return (
    <FrameChrome>
      <div className="mx-auto grid w-full max-w-xs grid-cols-2 gap-3">
        <div className="rounded-lg border-2 border-accent bg-bg-raised p-3">
          <div className="h-1.5 w-3/4 rounded bg-text-muted/40" />
          <div className="mt-2 h-1.5 w-full rounded bg-border" />
          <div className="mt-1.5 h-1.5 w-2/3 rounded bg-border" />
        </div>
        <div className="rounded-lg border border-border bg-bg-raised p-3 opacity-60">
          <div className="h-1.5 w-2/3 rounded bg-text-muted/40" />
          <div className="mt-2 h-1.5 w-full rounded bg-border" />
          <div className="mt-1.5 h-1.5 w-1/2 rounded bg-border" />
        </div>
      </div>
    </FrameChrome>
  );
}

function ModeVisual() {
  return (
    <FrameChrome>
      <div className="mx-auto flex w-full max-w-xs overflow-hidden rounded-lg border border-border">
        <div className="flex-1 bg-bg-raised px-4 py-3 text-center text-xs text-text-faint">Study</div>
        <div className="flex-1 bg-accent px-4 py-3 text-center text-xs font-medium text-text-inverse">Paper</div>
      </div>
      <p className="mx-auto mt-3 max-w-xs text-center text-[11px] text-text-faint">
        A pre-empirical research proposal — no fabricated results.
      </p>
    </FrameChrome>
  );
}

function LiveVisual() {
  const rows = [
    { label: "Search", state: "done" },
    { label: "Extraction", state: "done" },
    { label: "Confidence scoring", state: "active" },
    { label: "Contradiction check", state: "pending" },
    { label: "Report", state: "pending" },
  ];
  return (
    <FrameChrome>
      <div className="mx-auto w-full max-w-xs space-y-2.5">
        {rows.map((r) => (
          <div key={r.label} className="flex items-center gap-3">
            <span
              className={`h-2 w-2 shrink-0 rounded-full ${
                r.state === "done" ? "bg-success" : r.state === "active" ? "animate-pulse-glow bg-accent" : "bg-neutral-dim"
              }`}
            />
            <span className={`text-xs ${r.state === "pending" ? "text-text-faint" : "text-text-muted"}`}>{r.label}</span>
          </div>
        ))}
      </div>
    </FrameChrome>
  );
}

function ReportVisual() {
  return (
    <FrameChrome>
      <div className="mx-auto w-full max-w-xs rounded-lg border border-border bg-bg-raised p-4">
        <div className="flex items-center justify-between">
          <div className="h-2 w-2/5 rounded bg-text-muted/50" />
          <ConfidenceBadge label="high" />
        </div>
        <div className="mt-3 h-1.5 w-full rounded bg-border" />
        <div className="mt-1.5 h-1.5 w-5/6 rounded bg-border" />
        <div className="mt-1.5 h-1.5 w-2/3 rounded bg-border" />
        <div className="mt-3 inline-block rounded border border-accent-dim px-2 py-1 font-mono text-[10px] text-accent">
          PDF
        </div>
      </div>
    </FrameChrome>
  );
}

const VISUALS = [TopicVisual, DirectionsVisual, ModeVisual, LiveVisual, ReportVisual];

export function ScrollSteps() {
  const [active, setActive] = useState(0);
  const refs = useRef<(HTMLDivElement | null)[]>([]);

  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            setActive(Number((entry.target as HTMLElement).dataset.index));
          }
        }
      },
      { rootMargin: "-40% 0px -40% 0px", threshold: 0 }
    );
    refs.current.forEach((el) => el && observer.observe(el));
    return () => observer.disconnect();
  }, []);

  return (
    <section className="mx-auto max-w-6xl px-6 py-24">
      <Reveal>
        <h2 className="font-serif text-3xl text-text sm:text-4xl">Five steps, start to finish.</h2>
      </Reveal>

      <div className="mt-16 grid grid-cols-1 gap-12 md:grid-cols-[1fr_1fr]">
        <div>
          {STEPS.map((step, i) => (
            <div
              key={step.title}
              ref={(el) => {
                refs.current[i] = el;
              }}
              data-index={i}
              className="flex min-h-[42vh] flex-col justify-center md:min-h-[55vh]"
            >
              <span className={`font-mono text-xs transition-colors ${active === i ? "text-accent" : "text-text-faint"}`}>
                {String(i + 1).padStart(2, "0")}
              </span>
              <h3 className={`mt-2 text-2xl font-semibold transition-colors ${active === i ? "text-text" : "text-text-faint"}`}>
                {step.title}
              </h3>
              <p className={`mt-2 max-w-sm text-[15px] leading-relaxed transition-colors ${active === i ? "text-text-muted" : "text-text-faint"}`}>
                {step.body}
              </p>
            </div>
          ))}
        </div>

        <div className="hidden md:block">
          <div className="sticky top-28 h-[380px]">
            {VISUALS.map((Visual, i) => (
              <div
                key={i}
                className="absolute inset-0 transition-opacity duration-500"
                style={{ opacity: active === i ? 1 : 0, pointerEvents: active === i ? "auto" : "none" }}
              >
                <Visual />
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
