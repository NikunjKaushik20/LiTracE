# AscendantAgents — AI Academic Research Assistant

Built for NSUT's AscendantAgents hackathon, problem statement 2: an AI agent
that speeds up literature review — searches and summarizes relevant papers,
extracts key findings/methods/citations, organizes a structured
bibliography, and (bonus) flags contradicting findings across papers.

## What this is

An interactive multi-agent pipeline: give it a topic, it proposes several
candidate research directions with a strengths/weaknesses analysis grounded
in a real literature scan, you pick one, and it runs the full pipeline
against that direction in one of two modes:

- **Study mode** (default here) — a structured literature-review report:
  extracted findings with a statistically-grounded confidence score per
  finding, evidence-backed contradiction flags between papers, and a real
  bibliography. No paper is written.
- **Paper mode** — the same research pipeline, but drafts an actual academic
  paper (abstract → introduction → related work → proposed approach →
  discussion → conclusion → bibliography) for the chosen direction.

## Why the confidence scoring and contradiction detection are more than "ask
an LLM if these disagree"

Every extracted finding gets a **Bayesian lower-confidence-bound (LCB)
score** derived from how later papers have actually treated it (citation
context classified as support / contradict / neutral), not a raw citation
count. This is the same Beta-Binomial LCB math used in the author's own
published trust-routing research (TRACE — see `core/confidence.py` for the
port), reframed from "is this provider reliable" to "does this finding still
hold." A CUSUM change-point check (`core/consensus_shift.py`) additionally
watches for a finding whose support is eroding over time. Contradiction
flags always carry the quoted evidence sentence and source citation, never
a bare claim.

## Pipeline

`direction_proposer → search → extraction → confidence → contradiction
→ consensus_shift → (paper: method_designer → writer → editor) |
(study: report_compiler) → citation_formatter`

See `agents/` for each module. Core support in `core/`: `schemas.py`,
`llm_client.py` (OpenAI `gpt-4o-mini`), `s2_client.py` (Semantic Scholar),
`arxiv_client.py`, `config.py`.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # fill in OPENAI_API_KEY
python main.py
```

`main.py` runs the interactive CLI: enter a topic, review the proposed
directions with strengths/weaknesses, pick one, pick a mode, and the
pipeline runs, saving output to `output/`.

A thin FastAPI app (`api/app.py`) exposes the same pipeline as HTTP
endpoints for a future frontend — no UI is built yet by design; this phase
is backend-only.

## Status

See the project task list for current build progress. `consensus_shift`
(the time-series consensus-drift feature) is validated offline against
known examples before being relied on for an arbitrary live topic — real
citation data is noisy, and that feature is the one place in this pipeline
where a live demo on an untested topic could show a weak or misleading
pattern.
