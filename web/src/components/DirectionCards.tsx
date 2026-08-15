"use client";

import { useState } from "react";
import type { ResearchDirection, SpecialistPersona } from "@/lib/types";
import { Button } from "./ui/Button";
import { Card } from "./ui/Card";
import { Reveal } from "./ui/Reveal";

export function DirectionCards({
  topic,
  directions,
  specialists,
  onContinue,
}: {
  topic: string;
  directions: ResearchDirection[];
  specialists: SpecialistPersona[];
  onContinue: (direction: ResearchDirection) => void;
}) {
  const [selected, setSelected] = useState<number | null>(null);

  return (
    <div className="mx-auto max-w-4xl px-6 py-14">
      <Reveal>
        <p className="text-xs font-medium uppercase tracking-wider text-accent">{topic}</p>
        <h2 className="mt-2 text-2xl font-semibold text-text">Choose a research direction</h2>
        <p className="mt-1 text-sm text-text-muted">
          Each angle is grounded in a real scan of the existing literature — not just a guess.
        </p>
      </Reveal>

      {specialists.length > 0 && (
        <Reveal delay={40}>
          <div className="mt-6 rounded-lg border border-border bg-surface px-4 py-3.5">
            <p className="text-[11px] font-medium uppercase tracking-wide text-text-faint">Advised by</p>
            <div className="mt-2 space-y-2">
              {specialists.map((s) => (
                <div key={s.title}>
                  <p className="text-sm font-medium text-text">{s.title}</p>
                  <p className="mt-0.5 text-xs text-text-muted">{s.expertise_summary}</p>
                </div>
              ))}
            </div>
          </div>
        </Reveal>
      )}

      <div className="mt-8 grid grid-cols-1 gap-4 sm:grid-cols-2">
        {directions.map((d, i) => (
          <Reveal key={d.title} delay={i * 80}>
            <Card hoverable selected={selected === i} onClick={() => setSelected(i)}>
              <h3 className="text-[15px] font-semibold text-text">{d.title}</h3>
              <p className="mt-1.5 text-sm text-text-muted">{d.description}</p>

              <div className="mt-4 space-y-2">
                <div>
                  <p className="text-[11px] font-medium uppercase tracking-wide text-success">Strengths</p>
                  <ul className="mt-1 space-y-0.5">
                    {d.strengths.map((s, j) => (
                      <li key={j} className="text-xs text-text-muted">
                        · {s}
                      </li>
                    ))}
                  </ul>
                </div>
                <div>
                  <p className="text-[11px] font-medium uppercase tracking-wide text-danger">Weaknesses</p>
                  <ul className="mt-1 space-y-0.5">
                    {d.weaknesses.map((w, j) => (
                      <li key={j} className="text-xs text-text-muted">
                        · {w}
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            </Card>
          </Reveal>
        ))}
      </div>

      <div className="mt-8 flex justify-end">
        <Button disabled={selected === null} onClick={() => selected !== null && onContinue(directions[selected])}>
          Continue
        </Button>
      </div>
    </div>
  );
}
