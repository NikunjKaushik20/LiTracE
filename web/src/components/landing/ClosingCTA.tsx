import Link from "next/link";
import { Reveal } from "../ui/Reveal";

const EXAMPLE_TOPICS = [
  "LLM hallucination detection",
  "intermittent fasting and cardiovascular risk",
  "trust and reputation in multi-agent systems",
];

export function ClosingCTA() {
  return (
    <section className="mx-auto max-w-3xl px-6 py-28 text-center">
      <Reveal>
        <h2 className="font-serif text-4xl leading-tight text-text sm:text-5xl">
          Bring a topic. Leave with something you can cite.
        </h2>
      </Reveal>

      <Reveal delay={100}>
        <Link
          href="/start"
          className="mt-9 inline-flex items-center justify-center gap-2 rounded-lg bg-accent px-7 py-3 text-sm font-medium text-text-inverse transition-all duration-200 hover:bg-accent-hover hover:shadow-[0_0_28px_-6px_var(--accent)] active:scale-[0.98]"
        >
          Start exploring
        </Link>
      </Reveal>

      <Reveal delay={180} className="mt-6 flex flex-wrap items-center justify-center gap-2">
        {EXAMPLE_TOPICS.map((t) => (
          <Link
            key={t}
            href={`/start?topic=${encodeURIComponent(t)}`}
            className="rounded-full border border-border px-3.5 py-1.5 text-xs text-text-muted transition-colors hover:border-accent-dim hover:text-text"
          >
            {t}
          </Link>
        ))}
      </Reveal>
    </section>
  );
}
