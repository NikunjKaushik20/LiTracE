# LiTracE — AI Academic Research Assistant

Built for NSUT's LiTracE hackathon, problem statement 2: an AI agent
that speeds up literature review — searches and summarizes relevant papers,
extracts key findings/methods/citations, organizes a structured
bibliography, and (bonus) flags contradicting findings across papers.

## What this is

An interactive multi-agent pipeline: give it a topic, it assembles a panel
of subject-matter specialists and proposes several candidate research
directions with a strengths/weaknesses analysis grounded in a real
literature scan, you pick one, and it runs the full pipeline against that
direction in one of two modes:

- **Study mode** — a structured literature-review report: extracted
  findings with a statistically-grounded confidence score per finding,
  evidence-backed contradiction flags between papers, and a real
  bibliography.
- **Paper mode** — the same research pipeline, plus a drafted document:
  Introduction, Related Work, Proposed Approach, an honest Evaluation Plan,
  a genuinely-executed Preliminary Experiment when one is possible, a
  Discussion, and a Conclusion. Exported as both Markdown and a compiled
  double-column IEEEtran PDF.

Live progress streams to the UI over SSE as each stage runs — this isn't a
spinner, it's a real stepper showing search results landing, findings
counting up, and contradictions/consensus-shifts highlighted the moment
they're detected.

## Why this isn't "ask an LLM to write a paper"

Three design choices exist specifically because that naive version is
either useless (a generic summary) or dishonest (a fabricated Results
section):

**1. Confidence scoring and contradiction detection are statistically
grounded, not vibes.** Every extracted finding gets a **Bayesian
lower-confidence-bound (LCB) score** derived from how later papers have
actually treated it (citation context classified as support / contradict /
neutral), not a raw citation count. This is the same Beta-Binomial LCB math
used in the author's own published trust-routing research (TRACE — see
`agents/confidence.py` for the port), reframed from "is this provider
reliable" to "does this finding still hold." A CUSUM change-point check
(`agents/consensus_shift.py`) additionally watches for a finding whose
support is eroding over time. Contradiction flags always carry the quoted
evidence sentence and source citation, never a bare claim. Both are covered
by real true-positive / negative-control tests, not just "never seen it
fail" — see `tests/`.

**2. Paper mode produces a Research Proposal, honestly labeled as one — not
a paper pretending to have results it doesn't have.** No experiments have
actually been run on real data, so the output says so, prominently, on
page one — not buried in a footnote. The "Proposed Approach" section
describes what would be built; the "Evaluation Plan" section describes how
it would be validated (baselines, metrics, statistical approach, and a
**conditional** decision on whether an ablation study is actually warranted
for this specific method — not padded in by default). Citations are real
(pulled live from Semantic Scholar/arXiv, not invented), but their
*characterization* in Related Work is LLM-generated from abstracts and is
flagged as unverified. This is the single biggest differentiator from every
other "AI paper generator": it refuses to hallucinate a Results section.

**3. When a real (if small) experiment is honestly possible, it actually
runs one.** After designing the evaluation plan, a separate stage decides
whether the proposed method's core mechanism can be meaningfully
illustrated by a small, synthetic-data Python script — true for
algorithmic/statistical/simulation-style methods, false for anything that
fundamentally needs real hardware, wet-lab work, or field data (a
"gut microbiome" or "topological qubit" method correctly declines rather
than faking a chart). If it's runnable, the pipeline generates a
constrained script (numpy/scipy/matplotlib/networkx + stdlib only),
statically scans it for dangerous operations *before* ever executing it,
runs it with a timeout, and reports the real numbers and a real chart it
produced — always labeled "preliminary, synthetic, illustrative," never
mistaken for the full evaluation. See `agents/experiment_runner.py`.

This is the one stage most exposed to live-execution risk (LLM-generated
code, run via subprocess), so `scripts/validate_demo_experiments.py`
exercises the conditional decision and, where applicable, the full
generate → safety-scan → execute path across the 5 official demo topics
ahead of time — a rehearsal/confidence pass, not a persistent cache; the
method proposal itself stays fully fresh on every real run, same as any
other topic.

## Subject-specialist personas

Before anything else runs, the pipeline assembles 1-2 PhD-level subject
specialists for the topic (`agents/specialist.py`) and uses their domain
vocabulary to ground both the proposed research directions and the
literature search queries. This exists because of a real, observed bug: a
generic "trust metrics" search on a distributed-systems topic drifted into
unrelated HCI/XAI literature, while a "PhD in Distributed Systems &
Cryptographic Trust" persona correctly searches for EigenTrust and
Sybil-resistance instead.

Five demo topics (spanning distinct fields) have a pre-generated, reviewed
persona panel cached on disk (`core/specialist_cache.json`,
`scripts/build_specialist_cache.py`) for reproducible live-demo runs. Every
other topic — including anything a judge types live — falls through to the
same generation path dynamically; nothing about the mechanism is
demo-topic-specific.

## Literature retrieval and relevance filtering

Retrieval (`agents/search.py`) queries Semantic Scholar and arXiv, then
applies two filters: an embedding-similarity ranking pass (cheap, coarse),
followed by an LLM relevance gate that actually reads each candidate's
title and abstract the way a domain expert would before citing it — because
embedding similarity alone does *not* reliably separate genuinely on-topic
papers from ones that only share generic surface vocabulary (verified
empirically: a paper on reputation-driven fairness in evolutionary game
theory scored *higher* by cosine similarity than several papers a domain
expert would call clearly more relevant to a trust/reputation topic). The
filter is explicitly allowed to return fewer papers than requested — for a
niche topic, a tight, accurate bibliography beats a padded one hedged with
"these may not be directly relevant" prose.

## Pipeline

```
specialist → direction_proposer → search → extraction → confidence
→ contradiction → consensus_shift
→ (paper mode: method_designer → evaluation_design → experiment_runner
    → writer → editor → latex_export)
→ (study mode: report_compiler)
```

See `agents/` for each module. Core support in `core/`: `schemas.py`,
`llm_client.py` (OpenAI-compatible; configurable model via `LLM_MODEL`),
`s2_client.py` (Semantic Scholar), `arxiv_client.py`, `config.py`.

## Architecture

- **Backend**: Python 3.11, FastAPI + Pydantic v2. `main.py` is an
  interactive CLI; `api/app.py` exposes the same pipeline over HTTP,
  including an SSE streaming endpoint (`POST /run/start` +
  `GET /run/stream/{job_id}`) for live progress, and a static file mount
  (`/files`) serving generated LaTeX/PDF/figure output.
- **Frontend** (`web/`): Next.js 16 (App Router) + Tailwind v4, dark theme,
  scroll-reveal animations, live SSE-driven progress stepper. Screens:
  landing → specialist-advised direction cards → mode select → live
  progress → report (findings/paper view with confidence badges,
  contradiction cards, downloadable PDF/LaTeX/Markdown).
- **LaTeX export** (`agents/latex_export.py`): real double-column IEEEtran
  `.tex`, auto-compiled to PDF via `pdflatex` if available on the machine
  (falls back to `.tex`-only, never breaks the pipeline). Figures are
  either computed directly from the run's own data (confidence-label
  distribution, publication-year spread) or, for the preliminary
  experiment, the real chart the executed script produced.

## Setup

**Backend:**
```bash
pip install -r requirements.txt
cp .env.example .env   # fill in OPENAI_API_KEY
python main.py         # interactive CLI
# or:
python -m uvicorn api.app:app --port 8000 --host 127.0.0.1   # API for the frontend
```

**Frontend:**
```bash
cd web
npm install
npm run dev             # http://localhost:3000, expects the API on :8000
```

**Tests:**
```bash
python -m pytest tests/
```

## Status

Backend and frontend both complete and tested end-to-end (real search/LLM
calls, real browser click-through) in both study and paper mode. A note on
one known, honest limitation: the writer's prose occasionally includes
inline math-like notation (e.g. `alpha_uv`) as plain text rather than real
LaTeX `$...$` math, so it renders as literal text rather than a typeset
subscript in both the Markdown and PDF output — cosmetic, not a
correctness issue, and not something either output currently fixes.

`consensus_shift` (the time-series consensus-drift feature) is validated
against known true-positive/negative-control examples in `tests/` before
being relied on for an arbitrary live topic — real citation data is noisy,
and that feature is the one place in this pipeline where a live demo on an
untested topic could show a weak or absent pattern (which is itself the
honest, correct behavior when no real shift exists).
