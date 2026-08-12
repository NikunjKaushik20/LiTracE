from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Stage -1: subject-specialist personas (grounds direction proposal + search
# in domain-appropriate framing — see agents/specialist.py)
# ---------------------------------------------------------------------------

class SpecialistPersona(BaseModel):
    title: str = Field(description="e.g. 'PhD in Distributed Systems & Cryptographic Trust'")
    expertise_summary: str = Field(description="2-3 sentences on what this specialist knows deeply and how they think about the topic")
    key_terminology: list[str] = Field(description="Terms/concepts a real expert in this field would use — grounds search query generation in the right vocabulary")
    evaluation_conventions: str = Field(description="How researchers in this specific field typically validate claims (e.g. benchmarks, statistical tests, wet-lab controls) — used later by the evaluation-design step")


class SpecialistPanel(BaseModel):
    specialists: list[SpecialistPersona]


# ---------------------------------------------------------------------------
# Stage 0: direction proposal
# ---------------------------------------------------------------------------

class ResearchDirection(BaseModel):
    title: str = Field(description="Short, specific framing of this research angle")
    description: str = Field(description="2-3 sentences describing this direction")
    strengths: list[str] = Field(description="Why this direction is promising")
    weaknesses: list[str] = Field(description="Real risks: feasibility, data availability, novelty, competition")
    search_queries: list[str] = Field(description="3-5 concrete search queries to retrieve literature for this direction")


class DirectionProposal(BaseModel):
    directions: list[ResearchDirection]


class DirectionProposalWithSpecialists(BaseModel):
    directions: list[ResearchDirection]
    specialists: list[SpecialistPersona]


# ---------------------------------------------------------------------------
# Stage 1: retrieval + extraction
# ---------------------------------------------------------------------------

class Paper(BaseModel):
    paper_id: str
    title: str
    authors: list[str] = []
    year: Optional[int] = None
    venue: Optional[str] = None
    abstract: Optional[str] = None
    url: Optional[str] = None
    citation_count: Optional[int] = None
    arxiv_id: Optional[str] = None


class Finding(BaseModel):
    finding_id: str
    paper_id: str
    statement: str = Field(description="One atomic claim/finding from the paper")
    finding_type: str = Field(description="e.g. result, method, limitation")
    quote: str = Field(description="The exact sentence(s) from the abstract/text supporting this")


class ExtractionResult(BaseModel):
    findings: list[Finding]
    methodology: Optional[str] = None
    dataset_or_population: Optional[str] = None
    citations_mentioned: list[str] = Field(default_factory=list)


class PaperNotes(BaseModel):
    """Per-paper methodology/dataset/citations — kept separate from Finding
    (which is atomic-claim-scoped) so the "extracts methods and citations"
    requirement has somewhere to actually land in the output instead of
    being computed and discarded."""
    paper_id: str
    methodology: Optional[str] = None
    dataset_or_population: Optional[str] = None
    citations_mentioned: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Stage: confidence scoring (LCB, ported from TRACE scorer.py)
# ---------------------------------------------------------------------------

class CitationStance(str, Enum):
    SUPPORT = "support"
    CONTRADICT = "contradict"
    NEUTRAL = "neutral"


class CitationContext(BaseModel):
    citing_paper_id: str
    citing_paper_year: Optional[int] = None
    context_sentence: str
    stance: CitationStance


class ConfidenceScore(BaseModel):
    finding_id: str
    successes: int
    failures: int
    lcb: float = Field(description="95% Bayesian lower confidence bound, Beta(1,3) prior")
    label: str = Field(description="high / moderate / low / insufficient-evidence")
    citation_contexts: list[CitationContext] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Stage: contradiction detection
# ---------------------------------------------------------------------------

class Contradiction(BaseModel):
    finding_a_id: str
    finding_b_id: str
    explanation: str
    evidence_a: str
    evidence_b: str
    confidence: str = Field(description="high / moderate / low")


# ---------------------------------------------------------------------------
# Stage: consensus shift (CUSUM, ported from TRACE detection.py)
# ---------------------------------------------------------------------------

class ConsensusShift(BaseModel):
    finding_id: str
    shift_detected: bool
    shift_year: Optional[int] = None
    narrative: str


# ---------------------------------------------------------------------------
# Stage 2a: paper mode
# ---------------------------------------------------------------------------

class ProposedMethod(BaseModel):
    approach_name: str
    description: str
    rationale: str


class EvaluationDesign(BaseModel):
    """A proposed, honest evaluation protocol for the proposed method — not
    executed results. Mirrors how a real researcher works after settling on
    an approach: pick baselines, pick metrics/validation conventions the
    field actually uses, and decide whether an ablation is warranted for
    THIS method specifically. Rendered directly from these fields (not
    LLM prose) so it can never drift into describing fabricated outcomes."""
    baselines: list[str] = Field(description="Existing methods/systems this approach should be compared against")
    metrics: list[str] = Field(description="Evaluation metrics standard for this field")
    experimental_setup: str = Field(description="Datasets/population/environment the evaluation would use")
    validation_approach: str = Field(description="Statistical test or validation convention appropriate to this field")
    ablation_needed: bool = Field(description="Whether this method has multiple non-trivial components whose individual contribution is unclear without an ablation study — not every method needs one")
    ablation_rationale: str = Field(description="Why an ablation is or is not warranted for this specific method — justify either answer")
    ablation_plan: list[str] = Field(default_factory=list, description="If ablation_needed, which components would be individually removed/varied and what each variant tests. Empty if not needed.")


class PreliminaryExperiment(BaseModel):
    """A small, honestly-labeled synthetic-data prototype — NOT the full
    evaluation described in EvaluationDesign. Only populated when the
    proposed method is the kind of thing a short script can meaningfully
    illustrate (an algorithm/simulation); left not-runnable for methods that
    fundamentally need real hardware, wet-lab work, or field data, rather
    than fabricating a chart for something that can't honestly be run here."""
    runnable: bool = Field(description="Whether a small synthetic-data script can meaningfully illustrate this method's core mechanism")
    rationale: str = Field(description="Why a prototype is or isn't appropriate for this specific method")
    baseline_name: Optional[str] = None
    script: Optional[str] = None
    metrics: Optional[dict] = None
    figure_filename: Optional[str] = None
    stdout: Optional[str] = None
    error: Optional[str] = None


class PaperSections(BaseModel):
    abstract: str
    introduction: str
    related_work: str
    proposed_approach: str
    discussion: str
    conclusion: str


class MethodPipelineStage(BaseModel):
    name: str = Field(description="Short label (2-5 words) suitable for a diagram box")
    description: str = Field(description="One sentence on what happens at this stage")


class MethodArchitecture(BaseModel):
    """Drives the TikZ pipeline diagram in the LaTeX export — describes the
    proposed method's own structure, not a result, so this is safe ground
    for a figure even though no experiments have been run."""
    stages: list[MethodPipelineStage] = Field(description="3-6 sequential stages of the proposed method's pipeline, in the order data/computation flows through them")


# ---------------------------------------------------------------------------
# Shared output
# ---------------------------------------------------------------------------

class BibliographyEntry(BaseModel):
    paper_id: str
    bibtex_key: str
    bibtex: str
    inline_citation: str


class PipelineRun(BaseModel):
    topic: str
    direction: ResearchDirection
    mode: str  # "paper" | "study"
    papers: list[Paper]
    findings: list[Finding]
    paper_notes: list[PaperNotes] = Field(default_factory=list)
    confidence_scores: list[ConfidenceScore]
    contradictions: list[Contradiction]
    consensus_shifts: list[ConsensusShift]
    bibliography: list[BibliographyEntry]
    evaluation_design: Optional[EvaluationDesign] = None
    preliminary_experiment: Optional[PreliminaryExperiment] = None
    paper_sections: Optional[PaperSections] = None
    report_markdown: Optional[str] = None
    latex_tex_path: Optional[str] = None
    latex_pdf_path: Optional[str] = None
