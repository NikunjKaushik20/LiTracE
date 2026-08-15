"use client";

import { useState } from "react";
import type { ResearchDirection } from "@/lib/types";
import { Button } from "./ui/Button";
import { Card } from "./ui/Card";
import { Reveal } from "./ui/Reveal";

const MODES = [
  {
    id: "study" as const,
    title: "Study mode",
    description: "A structured literature-review report — findings, confidence scores, flagged contradictions, bibliography. No paper written.",
  },
  {
    id: "paper" as const,
    title: "Paper mode",
    description: "A pre-empirical research proposal for this direction — related work, proposed approach, and an evaluation plan. No experiments are run; this is a proposal, not a validated result.",
  },
];

export function ModeSelect({
  direction,
  onRun,
}: {
  direction: ResearchDirection;
  onRun: (mode: "study" | "paper") => void;
}) {
  const [mode, setMode] = useState<"study" | "paper">("study");

  return (
    <div className="mx-auto max-w-2xl px-6 py-14">
      <Reveal>
        <p className="text-xs font-medium uppercase tracking-wider text-accent">{direction.title}</p>
        <h2 className="mt-2 text-2xl font-semibold text-text">Choose an output mode</h2>
      </Reveal>

      <div className="mt-8 grid grid-cols-1 gap-3 sm:grid-cols-2">
        {MODES.map((m, i) => (
          <Reveal key={m.id} delay={i * 100}>
            <Card hoverable selected={mode === m.id} onClick={() => setMode(m.id)}>
              <h3 className="text-[15px] font-semibold text-text">{m.title}</h3>
              <p className="mt-1.5 text-sm text-text-muted">{m.description}</p>
            </Card>
          </Reveal>
        ))}
      </div>

      <div className="mt-8 flex justify-end">
        <Button onClick={() => onRun(mode)}>Run</Button>
      </div>
    </div>
  );
}
