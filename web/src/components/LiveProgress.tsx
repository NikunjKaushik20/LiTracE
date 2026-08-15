"use client";

import { useEffect, useRef } from "react";
import type { RunStreamState } from "@/lib/useRunStream";
import type { Stage } from "@/lib/types";
import { Reveal } from "./ui/Reveal";

const STAGE_LABELS: Record<Stage, string> = {
  search: "Search",
  extraction: "Extraction",
  confidence: "Confidence scoring",
  contradiction: "Contradiction check",
  consensus_shift: "Consensus shift",
  method_design: "Method design",
  evaluation_design: "Evaluation plan",
  experiment: "Preliminary experiment",
  writing: "Drafting",
  editing: "Editing",
  report: "Report",
  latex_export: "LaTeX / PDF export",
};

const STUDY_STAGES: Stage[] = ["search", "extraction", "confidence", "contradiction", "consensus_shift", "report"];
const PAPER_STAGES: Stage[] = [
  "search",
  "extraction",
  "confidence",
  "contradiction",
  "consensus_shift",
  "method_design",
  "evaluation_design",
  "experiment",
  "writing",
  "editing",
  "report",
  "latex_export",
];

// Stages whose "completed" event carries a count worth surfacing as its own
// highlighted moment, rather than just ticking a stepper.
const HIGHLIGHT_STAGES = new Set<Stage>(["contradiction", "consensus_shift"]);

export function LiveProgress({ mode, stream }: { mode: "study" | "paper"; stream: RunStreamState }) {
  const stages = mode === "paper" ? PAPER_STAGES : STUDY_STAGES;
  const feedRef = useRef<HTMLDivElement>(null);

  const latestByStage = new Map<Stage, "started" | "completed">();
  for (const e of stream.events) latestByStage.set(e.stage, e.status);

  useEffect(() => {
    feedRef.current?.scrollTo({ top: feedRef.current.scrollHeight, behavior: "smooth" });
  }, [stream.events.length]);

  return (
    <div className="mx-auto grid max-w-4xl grid-cols-1 gap-8 px-6 py-14 sm:grid-cols-[200px_1fr]">
      <Reveal>
        <ol className="space-y-1">
          {stages.map((stage) => {
            const status = latestByStage.get(stage);
            const done = status === "completed";
            const active = status === "started";
            return (
              <li key={stage} className="flex items-center gap-3 py-1.5 text-sm">
                <span
                  className={`h-2 w-2 shrink-0 rounded-full transition-colors ${
                    done ? "bg-success" : active ? "bg-accent animate-pulse-glow" : "bg-neutral-dim"
                  }`}
                />
                <span className={done ? "text-text" : active ? "text-accent" : "text-text-faint"}>
                  {STAGE_LABELS[stage]}
                </span>
              </li>
            );
          })}
        </ol>
      </Reveal>

      <div>
        <div ref={feedRef} className="max-h-[60vh] space-y-2 overflow-y-auto pr-2">
          {stream.events.map((e, i) => {
            const highlight = HIGHLIGHT_STAGES.has(e.stage) && e.status === "completed";
            return (
              <div
                key={i}
                className={`animate-fade-in-up rounded-lg border px-4 py-2.5 text-sm ${
                  highlight
                    ? "border-accent-dim bg-accent-dim/10 text-text"
                    : "border-border bg-surface text-text-muted"
                }`}
              >
                {highlight && <span className="mr-1.5">✦</span>}
                {e.message}
              </div>
            );
          })}
          {stream.error && (
            <div className="rounded-lg border border-danger/30 bg-danger-dim px-4 py-2.5 text-sm text-danger">
              {stream.error}
            </div>
          )}
        </div>
        {!stream.finished && (
          <p className="mt-4 text-xs text-text-faint">
            This makes real search and LLM calls — a full run takes a couple of minutes.
          </p>
        )}
      </div>
    </div>
  );
}
