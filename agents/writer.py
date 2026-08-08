"""Paper mode: draft all sections of the paper in one grounded pass.

One structured call producing every section (rather than one call per
section) so the sections stay mutually consistent and cite the same set of
findings/contradictions — separate calls risk the introduction and
discussion drifting apart on what was actually found.
"""
from core.llm_client import structured_completion
from core.schemas import (
    Contradiction,
    Finding,
    Paper,
    PaperSections,
    ProposedMethod,
    ResearchDirection,
)


def draft_paper(
    topic: str,
    direction: ResearchDirection,
    papers: list[Paper],
    findings: list[Finding],
    contradictions: list[Contradiction],
    method: ProposedMethod,
) -> PaperSections:
    findings_block = "\n".join(f"- ({f.paper_id}) {f.statement}" for f in findings[:40]) or "(none)"
    contradictions_block = (
        "\n".join(f"- {c.explanation}" for c in contradictions) or "(none detected)"
    )
    sources_block = "\n".join(f"- {p.title} ({p.year})" for p in papers[:30])

    return structured_completion(
        system=(
            "You are writing an academic paper. Use only the findings, sources, and "
            "contradictions provided — do not invent citations, statistics, or results "
            "that are not grounded in the material given. The 'related_work' section "
            "must accurately reflect the findings list, including any contradictions. "
            "The 'proposed_approach' section should present the given method as the "
            "paper's contribution. Write in formal academic prose, not bullet points."
        ),
        user=(
            f"Topic: {topic}\n"
            f"Direction: {direction.title} — {direction.description}\n\n"
            f"Proposed method: {method.approach_name}\n{method.description}\n"
            f"Rationale: {method.rationale}\n\n"
            f"Sources:\n{sources_block}\n\n"
            f"Findings:\n{findings_block}\n\n"
            f"Contradictions among findings:\n{contradictions_block}\n\n"
            "Draft all sections of the paper."
        ),
        response_model=PaperSections,
        temperature=0.4,
    )
