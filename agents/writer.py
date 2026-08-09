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
    PaperNotes,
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
    paper_notes: list[PaperNotes] | None = None,
) -> PaperSections:
    findings_block = "\n".join(f"- ({f.paper_id}) {f.statement}" for f in findings[:40]) or "(none)"
    contradictions_block = (
        "\n".join(f"- {c.explanation}" for c in contradictions) or "(none detected)"
    )
    sources_block = "\n".join(f"- {p.title} ({p.year})" for p in papers[:30])

    methods_block = "(none extracted)"
    if paper_notes:
        lines = []
        for note in paper_notes[:30]:
            parts = []
            if note.methodology:
                parts.append(f"method: {note.methodology}")
            if note.dataset_or_population:
                parts.append(f"data: {note.dataset_or_population}")
            if parts:
                lines.append(f"- ({note.paper_id}) {'; '.join(parts)}")
        methods_block = "\n".join(lines) or methods_block

    return structured_completion(
        system=(
            "You are writing an academic paper. Use only the findings, sources, methods, and "
            "contradictions provided — do not invent citations, statistics, or results "
            "that are not grounded in the material given. The 'related_work' section "
            "must accurately reflect the findings list, including any contradictions, and "
            "should note prior methodology/datasets where relevant. The 'proposed_approach' "
            "section should present the given method as the paper's contribution. Write in "
            "formal academic prose, not bullet points."
        ),
        user=(
            f"Topic: {topic}\n"
            f"Direction: {direction.title} — {direction.description}\n\n"
            f"Proposed method: {method.approach_name}\n{method.description}\n"
            f"Rationale: {method.rationale}\n\n"
            f"Sources:\n{sources_block}\n\n"
            f"Findings:\n{findings_block}\n\n"
            f"Prior methods/datasets used in the literature:\n{methods_block}\n\n"
            f"Contradictions among findings:\n{contradictions_block}\n\n"
            "Draft all sections of the paper."
        ),
        response_model=PaperSections,
        temperature=0.4,
    )
