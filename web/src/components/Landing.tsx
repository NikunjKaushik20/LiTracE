"use client";

import { useState } from "react";
import { Button } from "./ui/Button";
import { Reveal } from "./ui/Reveal";

const EXAMPLE_TOPICS = [
  "LLM hallucination detection",
  "intermittent fasting and cardiovascular risk",
  "trust and reputation in multi-agent systems",
];

export function Landing({
  onSubmit,
  loading,
}: {
  onSubmit: (topic: string) => void;
  loading: boolean;
}) {
  const [topic, setTopic] = useState("");

  return (
    <div className="mx-auto flex min-h-[calc(100vh-65px)] max-w-2xl flex-col items-center justify-center px-6 text-center">
      <Reveal>
        <h1 className="text-4xl font-semibold tracking-tight text-text sm:text-5xl">
          Literature review,{" "}
          <span className="text-accent">done properly</span>
        </h1>
        <p className="mt-4 text-base text-text-muted">
          Findings with confidence scores, contradictions flagged with evidence,
          and a structured bibliography — not just a summary.
        </p>
      </Reveal>

      <Reveal delay={120} className="mt-10 w-full">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (topic.trim() && !loading) onSubmit(topic.trim());
          }}
          className="flex w-full items-center gap-2 rounded-xl border border-border bg-surface p-2 transition-colors focus-within:border-accent-dim"
        >
          <input
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="Enter a research topic..."
            className="flex-1 bg-transparent px-3 py-2.5 text-sm text-text placeholder:text-text-faint outline-none"
            disabled={loading}
          />
          <Button type="submit" disabled={!topic.trim() || loading}>
            {loading ? "Scanning..." : "Explore"}
          </Button>
        </form>
      </Reveal>

      <Reveal delay={220} className="mt-5 flex flex-wrap items-center justify-center gap-2">
        {EXAMPLE_TOPICS.map((t) => (
          <button
            key={t}
            onClick={() => !loading && onSubmit(t)}
            className="rounded-full border border-border px-3 py-1.5 text-xs text-text-muted transition-colors hover:border-accent-dim hover:text-text cursor-pointer disabled:opacity-40"
            disabled={loading}
          >
            {t}
          </button>
        ))}
      </Reveal>
    </div>
  );
}
