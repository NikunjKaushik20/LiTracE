"use client";

import { useState } from "react";
import { Button } from "../ui/Button";
import { Reveal } from "../ui/Reveal";

const EXAMPLE_TOPICS = [
  "LLM hallucination detection",
  "intermittent fasting and cardiovascular risk",
  "trust and reputation in multi-agent systems",
];

export function PromptScreen({
  onSubmit,
  loading,
  initialTopic = "",
}: {
  onSubmit: (topic: string) => void;
  loading: boolean;
  initialTopic?: string;
}) {
  const [topic, setTopic] = useState(initialTopic);

  return (
    <div className="mx-auto flex min-h-screen max-w-2xl flex-col items-center justify-center px-6 text-center">
      <Reveal>
        <p className="font-mono text-xs text-text-faint">01 / topic</p>
        <h1 className="mt-4 text-4xl font-semibold tracking-tight text-text sm:text-5xl">
          What are you researching?
        </h1>
      </Reveal>

      <Reveal delay={100} className="mt-10 w-full">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (topic.trim() && !loading) onSubmit(topic.trim());
          }}
          className="flex w-full items-center gap-2 rounded-xl border border-border bg-surface p-2 shadow-[var(--shadow-2)] transition-colors focus-within:border-accent-dim"
        >
          <label htmlFor="topic-input" className="sr-only">
            Research topic
          </label>
          <input
            id="topic-input"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="Enter a research topic..."
            className="flex-1 bg-transparent px-3 py-2.5 text-sm text-text placeholder:text-text-faint outline-none"
            disabled={loading}
            autoFocus
          />
          <Button type="submit" disabled={!topic.trim() || loading}>
            {loading ? "Scanning..." : "Explore"}
          </Button>
        </form>
      </Reveal>

      <Reveal delay={200} className="mt-5 flex flex-wrap items-center justify-center gap-2">
        {EXAMPLE_TOPICS.map((t) => (
          <button
            key={t}
            onClick={() => !loading && onSubmit(t)}
            className="cursor-pointer rounded-full border border-border px-3 py-1.5 text-xs text-text-muted transition-colors hover:border-accent-dim hover:text-text disabled:opacity-40"
            disabled={loading}
          >
            {t}
          </button>
        ))}
      </Reveal>
    </div>
  );
}
