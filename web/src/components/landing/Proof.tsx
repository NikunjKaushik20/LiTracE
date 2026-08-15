import { Reveal } from "../ui/Reveal";
import { Badge } from "../ui/Badge";

function ConfidenceMini() {
  return (
    <div className="w-full max-w-xs rounded-xl border border-border bg-surface p-5">
      <p className="font-mono text-[11px] text-text-faint">lower confidence bound</p>
      <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-neutral-dim">
        <div className="h-full w-[82%] rounded-full bg-accent" />
      </div>
      <div className="mt-2 flex justify-between text-xs text-text-faint">
        <span>0.0</span>
        <span className="font-mono text-accent">0.82</span>
        <span>1.0</span>
      </div>
      <p className="mt-3 text-xs text-text-muted">from 14 citing papers · 12 support, 1 contradict</p>
    </div>
  );
}

function HonestyMini() {
  return (
    <div className="w-full max-w-xs rounded-xl border border-border bg-surface p-5">
      <p className="flex items-center gap-2 text-sm text-text-faint line-through decoration-danger/60">
        4. Results
      </p>
      <p className="mt-2 flex items-center gap-2 text-sm text-text">
        <span className="text-accent">4.</span> Evaluation Plan
      </p>
      <p className="mt-3 text-xs italic leading-relaxed text-text-muted">
        &ldquo;No experiments have been executed as part of this run — no
        results are reported here.&rdquo;
      </p>
    </div>
  );
}

function ExperimentMini() {
  const bars = [
    { label: "proposed", value: 0.86 },
    { label: "baseline", value: 0.54 },
  ];
  return (
    <div className="w-full max-w-xs rounded-xl border border-border bg-surface p-5">
      <p className="font-mono text-[11px] text-text-faint">synthetic sanity check</p>
      <div className="mt-4 flex items-end gap-4">
        {bars.map((b) => (
          <div key={b.label} className="flex flex-1 flex-col items-center gap-2">
            <div className="flex h-20 w-full items-end overflow-hidden rounded-md bg-neutral-dim">
              <div
                className={`w-full rounded-md ${b.label === "proposed" ? "bg-accent" : "bg-neutral"}`}
                style={{ height: `${b.value * 100}%` }}
              />
            </div>
            <span className="text-[11px] text-text-faint">{b.label}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function GroundingMini() {
  return (
    <div className="w-full max-w-xs rounded-xl border border-border bg-surface p-5">
      <p className="font-mono text-[11px] text-text-faint">relevance screen</p>
      <div className="mt-3 space-y-2">
        <div className="flex items-center justify-between rounded-md border border-danger/30 bg-danger-dim/40 px-3 py-1.5 text-xs text-text-muted">
          <span>Trust in FPS-game RL agents</span>
          <Badge tone="danger">dropped</Badge>
        </div>
        <div className="flex items-center justify-between rounded-md border border-success/30 bg-success-dim/40 px-3 py-1.5 text-xs text-text">
          <span>Sybil-resistant reputation graphs</span>
          <Badge tone="success">kept</Badge>
        </div>
      </div>
    </div>
  );
}

const ITEMS = [
  {
    title: "Confidence you can audit",
    body: "Every finding gets a Bayesian lower-confidence-bound score derived from how later papers actually cited it — support, contradiction, or neutral — not a raw citation count.",
    visual: ConfidenceMini,
  },
  {
    title: "Honest about what's proven",
    body: "Paper mode never fabricates a Results section. If nothing has been validated, the output says so on page one, in the section headings themselves.",
    visual: HonestyMini,
  },
  {
    title: "Real experiments, when it's honest to run one",
    body: "When a method's core mechanism can be meaningfully illustrated by a small synthetic-data script, the pipeline generates, safety-checks, and executes it for real.",
    visual: ExperimentMini,
  },
  {
    title: "Grounded in the right subfield",
    body: "Subject-matter specialists steer search in the field's own vocabulary, and a second pass reads each candidate the way a reviewer would before it reaches your bibliography.",
    visual: GroundingMini,
  },
];

export function Proof() {
  return (
    <section className="mx-auto max-w-5xl px-6 py-24">
      <Reveal>
        <h2 className="max-w-xl font-serif text-3xl leading-tight text-text sm:text-4xl">
          A naive version of this is either a generic summary or a confident fabrication.
        </h2>
      </Reveal>

      <div className="mt-16 divide-y divide-border-muted">
        {ITEMS.map((item, i) => {
          const Visual = item.visual;
          const flip = i % 2 === 1;
          return (
            <Reveal key={item.title} delay={i * 60}>
              <div
                className={`grid grid-cols-1 items-center gap-10 py-14 md:grid-cols-2 md:gap-16 ${
                  flip ? "md:[&>*:first-child]:order-2" : ""
                }`}
              >
                <div>
                  <span className="font-mono text-xs text-text-faint">{String(i + 1).padStart(2, "0")}</span>
                  <h3 className="mt-3 text-2xl font-semibold tracking-tight text-text">{item.title}</h3>
                  <p className="mt-3 max-w-md text-[15px] leading-relaxed text-text-muted">{item.body}</p>
                </div>
                <div className="flex justify-center md:justify-start">
                  <Visual />
                </div>
              </div>
            </Reveal>
          );
        })}
      </div>
    </section>
  );
}
