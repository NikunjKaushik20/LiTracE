# LiTracE

AI academic research assistant. Give it a topic; it assembles domain
specialists, proposes grounded research directions, retrieves and
relevance-filters real literature, scores every finding's confidence with
Bayesian statistics, flags evidence-backed contradictions, and — in paper
mode — drafts an honestly-labeled Research Proposal (never a fabricated
Results section), conditionally runs a real small-scale experiment when
that's actually possible, and exports a compiled double-column IEEEtran
PDF.

See [LiTracE.md](LiTracE.md) for the full pipeline,
architecture, and the reasoning behind the design choices — in particular
why paper mode refuses to fake results and what it does instead.

## Why it's not just "ask an LLM to summarize some papers"

- **Statistically grounded, not vibes**: Bayesian lower-confidence-bound
  scoring per finding and CUSUM change-point detection for eroding
  consensus, both ported from the author's own published trust-routing
  research — covered by real regression tests in `tests/`.
- **Honest about what it hasn't done**: paper mode produces a clearly
  labeled pre-empirical Research Proposal, not a paper pretending to have
  validated results.
- **Actually runs a real experiment when that's honest to do**: a
  conditional stage decides whether the proposed method can be
  meaningfully illustrated by a small synthetic-data script — if so, it
  generates, safety-scans, executes it, and reports the real numbers and
  chart it produced; if not (wet-lab, hardware, field-data methods), it
  says so instead of fabricating a graph.
- **Specialist-grounded retrieval**: subject-matter-expert personas ground
  both direction proposals and search queries in real domain vocabulary,
  fixing an observed failure mode where generic queries drifted into the
  wrong subfield's literature.

## Quickstart

**Backend:**
```bash
pip install -r requirements.txt
cp .env.example .env   # set OPENAI_API_KEY
python main.py         # interactive CLI
```

To use the web UI instead, run the API server:
```bash
python -m uvicorn api.app:app --port 8000 --host 127.0.0.1
```

**Frontend:**
```bash
cd web
npm install
npm run dev             # http://localhost:3000
```

**Tests:**
```bash
python -m pytest tests/
```
