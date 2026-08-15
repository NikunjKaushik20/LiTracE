import Link from "next/link";
import { Reveal } from "../ui/Reveal";
import { FindingCardDemo } from "./FindingCardDemo";

export function Hero() {
  return (
    <section className="bg-grid-fade relative overflow-hidden">
      <div className="mx-auto grid max-w-6xl grid-cols-1 items-center gap-16 px-6 pb-24 pt-20 lg:grid-cols-[1.1fr_0.9fr] lg:pb-32 lg:pt-28">
        <div>
          <Reveal>
            <p className="text-sm text-text-faint">Research assistant</p>
          </Reveal>

          <Reveal delay={70}>
            <h1 className="mt-5 font-serif text-5xl leading-[1.05] tracking-tight text-text sm:text-6xl">
              Literature review,
              <br />
              <span className="text-accent">done properly.</span>
            </h1>
          </Reveal>

          <Reveal delay={150}>
            <p className="mt-6 max-w-md text-[17px] leading-relaxed text-text-muted">
              Findings scored with a real confidence bound, contradictions traced to
              the sentence that raised them, and a bibliography pulled from actual
              papers — not summarized from memory.
            </p>
          </Reveal>

          <Reveal delay={230}>
            <div className="mt-9 flex flex-wrap items-center gap-4">
              <Link
                href="/start"
                className="inline-flex items-center justify-center gap-2 rounded-lg bg-accent px-6 py-3 text-sm font-medium text-text-inverse transition-all duration-200 hover:bg-accent-hover hover:shadow-[0_0_28px_-6px_var(--accent)] active:scale-[0.98]"
              >
                Start exploring
              </Link>
              <span className="text-xs text-text-faint">A full run takes a couple of minutes.</span>
            </div>
          </Reveal>
        </div>

        <Reveal delay={180} className="mx-auto w-full max-w-sm lg:mx-0">
          <FindingCardDemo />
        </Reveal>
      </div>
    </section>
  );
}
