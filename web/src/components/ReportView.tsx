"use client";

import { useState } from "react";
import { API_URL } from "@/lib/api";
import type { PipelineRun } from "@/lib/types";
import { Badge, ConfidenceBadge } from "./ui/Badge";
import { Button } from "./ui/Button";
import { Card } from "./ui/Card";
import { Reveal } from "./ui/Reveal";

function download(filename: string, content: string) {
  const blob = new Blob([content], { type: "text/markdown" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <button
      onClick={() => {
        navigator.clipboard.writeText(text);
        setCopied(true);
        setTimeout(() => setCopied(false), 1500);
      }}
      className="rounded-md border border-border px-2 py-1 text-[11px] text-text-muted transition-colors hover:border-accent-dim hover:text-accent cursor-pointer"
    >
      {copied ? "Copied" : "Copy BibTeX"}
    </button>
  );
}

export function ReportView({ run }: { run: PipelineRun }) {
  const paperByI = new Map(run.papers.map((p) => [p.paper_id, p]));
  const scoreByFinding = new Map(run.confidence_scores.map((s) => [s.finding_id, s]));
  const findingById = new Map(run.findings.map((f) => [f.finding_id, f]));
  const shiftsDetected = run.consensus_shifts.filter((s) => s.shift_detected);

  const filename = `${run.topic.replace(/[^a-z0-9]+/gi, "_")}_${run.mode}.md`;

  const hasEvaluation = !!run.evaluation_design;
  const experiment = run.preliminary_experiment;
  const hasExperiment = !!(experiment && experiment.runnable);
  const evaluationNum = 4;
  const experimentNum = hasEvaluation ? 5 : 4;
  const discussionNum = 4 + (hasEvaluation ? 1 : 0) + (hasExperiment ? 1 : 0);
  const conclusionNum = discussionNum + 1;

  return (
    <div className="mx-auto max-w-3xl px-6 py-14">
      <Reveal className="flex items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <p className="text-xs font-medium uppercase tracking-wider text-accent">{run.direction.title}</p>
            {run.mode === "paper" && <Badge tone="neutral">Research Proposal</Badge>}
          </div>
          <h1 className="mt-2 text-2xl font-semibold text-text sm:text-3xl">{run.topic}</h1>
          <p className="mt-2 text-sm text-text-muted">
            {run.papers.length} papers · {run.findings.length} findings ·{" "}
            {run.contradictions.length} contradiction{run.contradictions.length === 1 ? "" : "s"}
          </p>
        </div>
        <div className="flex items-center gap-2">
          {run.latex_pdf_path && (
            <Button variant="ghost" onClick={() => window.open(`${API_URL}${run.latex_pdf_path}`, "_blank")}>
              PDF
            </Button>
          )}
          {run.latex_tex_path && (
            <Button variant="ghost" onClick={() => window.open(`${API_URL}${run.latex_tex_path}`, "_blank")}>
              LaTeX
            </Button>
          )}
          <Button variant="ghost" onClick={() => download(filename, run.report_markdown ?? "")}>
            Download
          </Button>
        </div>
      </Reveal>

      {run.mode === "paper" && run.paper_sections && (
        <Reveal delay={50} className="mt-6 rounded-lg border border-border bg-surface px-4 py-3.5 text-xs text-text-muted">
          <span className="font-medium text-text">Status: pre-empirical research proposal.</span> No experiments
          have been executed and no results are reported anywhere below — the Proposed Approach and Evaluation
          Plan describe what would be built and tested, not validated findings. Citations were retrieved from
          Semantic Scholar/arXiv APIs; their characterization in Related Work is LLM-generated from abstracts and
          has not been independently verified.
        </Reveal>
      )}

      {run.mode === "paper" && run.paper_sections ? (
        <Reveal delay={100} className="mt-10 font-serif leading-relaxed text-text">
          <section className="mb-8">
            <h2 className="mb-2 text-lg font-semibold not-italic text-text">Abstract</h2>
            <p className="whitespace-pre-wrap text-[15px] text-text-muted">{run.paper_sections.abstract}</p>
          </section>
          <section className="mb-8">
            <h2 className="mb-2 text-lg font-semibold not-italic text-text">1. Introduction</h2>
            <p className="whitespace-pre-wrap text-[15px] text-text-muted">{run.paper_sections.introduction}</p>
          </section>
          <section className="mb-8">
            <h2 className="mb-2 text-lg font-semibold not-italic text-text">2. Related Work</h2>
            <p className="whitespace-pre-wrap text-[15px] text-text-muted">{run.paper_sections.related_work}</p>
          </section>
          <section className="mb-8">
            <h2 className="mb-2 text-lg font-semibold not-italic text-text">3. Proposed Approach</h2>
            <p className="whitespace-pre-wrap text-[15px] text-text-muted">{run.paper_sections.proposed_approach}</p>
          </section>

          {run.evaluation_design && (
            <section className="mb-8">
              <h2 className="mb-2 text-lg font-semibold not-italic text-text">{evaluationNum}. Evaluation Plan</h2>
              <p className="mb-3 text-xs italic text-text-faint">
                This section specifies the intended evaluation design. No experiments have been executed as
                part of this automated run — no results are reported here.
              </p>
              <div className="space-y-2 text-[15px] text-text-muted">
                <p>
                  <span className="font-medium text-text">Baselines: </span>
                  {run.evaluation_design.baselines.join("; ")}
                </p>
                <p>
                  <span className="font-medium text-text">Metrics: </span>
                  {run.evaluation_design.metrics.join("; ")}
                </p>
                <p>
                  <span className="font-medium text-text">Experimental setup: </span>
                  {run.evaluation_design.experimental_setup}
                </p>
                <p>
                  <span className="font-medium text-text">Validation approach: </span>
                  {run.evaluation_design.validation_approach}
                </p>
                <p>
                  <span className="font-medium text-text">
                    Ablation study ({run.evaluation_design.ablation_needed ? "warranted" : "not warranted for this method"}):{" "}
                  </span>
                  {run.evaluation_design.ablation_rationale}
                </p>
                {run.evaluation_design.ablation_plan.length > 0 && (
                  <ul className="ml-4 list-disc space-y-1">
                    {run.evaluation_design.ablation_plan.map((step, i) => (
                      <li key={i}>{step}</li>
                    ))}
                  </ul>
                )}
              </div>
            </section>
          )}

          {hasExperiment && experiment && (
            <section className="mb-8">
              <h2 className="mb-2 text-lg font-semibold not-italic text-text">
                {experimentNum}. Preliminary Experiment (synthetic, illustrative)
              </h2>
              {experiment.metrics && experiment.figure_filename ? (
                <>
                  <p className="mb-3 text-xs italic text-text-faint">
                    A small, synthetic-data sanity check of the proposed method&apos;s core mechanism against a
                    simple baseline — genuinely executed, but NOT the full evaluation described above, and not a
                    validated result on real data.
                  </p>
                  <p className="text-[15px] text-text-muted">
                    <span className="font-medium text-text">Baseline: </span>
                    {experiment.baseline_name ?? "(unspecified)"}
                  </p>
                  <ul className="mt-2 space-y-1 text-[15px] text-text-muted">
                    {Object.entries(experiment.metrics).map(([k, v]) => (
                      <li key={k}>
                        <span className="font-medium text-text">{k}:</span>{" "}
                        {typeof v === "number" || typeof v === "string" ? v : JSON.stringify(v)}
                      </li>
                    ))}
                  </ul>
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={`${API_URL}${experiment.figure_filename}`}
                    alt="Preliminary experiment figure"
                    className="mt-4 max-w-full rounded-lg border border-border bg-white"
                  />
                </>
              ) : (
                <p className="text-xs italic text-text-faint">
                  A preliminary synthetic-data prototype was attempted but did not complete successfully
                  {experiment.error ? ` (${experiment.error})` : ""} — no results are reported here.
                </p>
              )}
            </section>
          )}

          <section className="mb-8">
            <h2 className="mb-2 text-lg font-semibold not-italic text-text">{discussionNum}. Discussion</h2>
            <p className="whitespace-pre-wrap text-[15px] text-text-muted">{run.paper_sections.discussion}</p>
          </section>
          <section className="mb-8">
            <h2 className="mb-2 text-lg font-semibold not-italic text-text">{conclusionNum}. Conclusion</h2>
            <p className="whitespace-pre-wrap text-[15px] text-text-muted">{run.paper_sections.conclusion}</p>
          </section>
        </Reveal>
      ) : (
        <Reveal delay={100} className="mt-10">
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-text-muted">Findings</h2>
          <div className="space-y-3">
            {run.findings.map((f) => {
              const paper = paperByI.get(f.paper_id);
              const score = scoreByFinding.get(f.finding_id);
              return (
                <Card key={f.finding_id}>
                  <div className="flex items-start justify-between gap-3">
                    <p className="text-[15px] text-text">{f.statement}</p>
                    {score && <ConfidenceBadge label={score.label} />}
                  </div>
                  <p className="mt-1.5 text-xs text-text-faint">
                    {paper ? `${paper.title} (${paper.year ?? "n.d."})` : f.paper_id}
                    {score && ` · LCB ${score.lcb.toFixed(2)} · ${score.successes} supporting / ${score.failures} contradicting`}
                  </p>
                  <blockquote className="mt-2 border-l-2 border-border pl-3 text-xs italic text-text-muted">
                    “{f.quote}”
                  </blockquote>
                </Card>
              );
            })}
          </div>
        </Reveal>
      )}

      {shiftsDetected.length > 0 && (
        <Reveal delay={150} className="mt-10">
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-text-muted">Consensus shifts</h2>
          <div className="space-y-3">
            {shiftsDetected.map((s) => (
              <Card key={s.finding_id} className="border-accent-dim">
                <p className="text-sm text-text">{findingById.get(s.finding_id)?.statement ?? s.finding_id}</p>
                <p className="mt-1 text-xs text-accent">{s.narrative}</p>
              </Card>
            ))}
          </div>
        </Reveal>
      )}

      <Reveal delay={200} className="mt-10">
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-text-muted">Contradictions & caveats</h2>
        {run.contradictions.length === 0 ? (
          <p className="text-sm text-text-faint">No contradictions detected among the retrieved findings.</p>
        ) : (
          <div className="space-y-4">
            {run.contradictions.map((c, i) => {
              const fa = findingById.get(c.finding_a_id);
              const fb = findingById.get(c.finding_b_id);
              return (
                <Card key={i} className="border-danger/20">
                  <div className="mb-2 flex items-center justify-between">
                    <p className="text-sm text-text">{c.explanation}</p>
                    <Badge tone="danger">{c.confidence} confidence</Badge>
                  </div>
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    <div className="rounded-lg bg-bg p-3">
                      <p className="text-xs font-medium text-text-muted">{fa?.paper_id ?? c.finding_a_id}</p>
                      <p className="mt-1 text-xs italic text-text-muted">“{c.evidence_a}”</p>
                    </div>
                    <div className="rounded-lg bg-bg p-3">
                      <p className="text-xs font-medium text-text-muted">{fb?.paper_id ?? c.finding_b_id}</p>
                      <p className="mt-1 text-xs italic text-text-muted">“{c.evidence_b}”</p>
                    </div>
                  </div>
                </Card>
              );
            })}
          </div>
        )}
      </Reveal>

      {run.paper_notes.length > 0 && (
        <Reveal delay={250} className="mt-10">
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-text-muted">Methods & data per source</h2>
          <div className="space-y-2">
            {run.paper_notes.map((n) => {
              const paper = paperByI.get(n.paper_id);
              return (
                <div key={n.paper_id} className="rounded-lg border border-border px-4 py-2.5 text-xs">
                  <p className="font-medium text-text">{paper?.title ?? n.paper_id}</p>
                  {n.methodology && <p className="mt-1 text-text-muted">Method: {n.methodology}</p>}
                  {n.dataset_or_population && <p className="text-text-muted">Data: {n.dataset_or_population}</p>}
                </div>
              );
            })}
          </div>
        </Reveal>
      )}

      <Reveal delay={300} className="mt-10 pb-14">
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-text-muted">Bibliography</h2>
        <div className="space-y-2">
          {run.bibliography.map((b) => (
            <div key={b.paper_id} className="flex items-center justify-between gap-3 rounded-lg border border-border px-4 py-2.5">
              <p className="text-xs text-text-muted">{b.inline_citation}</p>
              <CopyButton text={b.bibtex} />
            </div>
          ))}
        </div>
      </Reveal>
    </div>
  );
}
