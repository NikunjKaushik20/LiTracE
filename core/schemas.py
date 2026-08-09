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


class PaperSections(BaseModel):
    abstract: str
    introduction: str
    related_work: str
    proposed_approach: str
    discussion: str
    conclusion: str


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
    paper_sections: Optional[PaperSections] = None
    report_markdown: Optional[str] = None
